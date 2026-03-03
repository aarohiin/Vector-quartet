"""
Rule Engine for Eligibility Checking
"""

import re
from typing import Dict, List, Any, Optional
from dataclasses import dataclass, field
from enum import Enum


class Operator(Enum):
    """Supported comparison operators."""
    EQ = 'eq'
    NEQ = 'neq'
    GT = 'gt'
    GTE = 'gte'
    LT = 'lt'
    LTE = 'lte'
    IN = 'in'
    NOT_IN = 'not_in'
    BETWEEN = 'between'
    REGEX = 'regex'


@dataclass
class Rule:
    """Single eligibility rule."""
    rule_id: str
    criteria_name: str
    field: str
    operator: Operator
    value: Any
    weight: float = 1.0
    mandatory: bool = False
    description: str = ''


@dataclass
class EligibilityResult:
    """Result of eligibility evaluation."""
    scheme_id: str
    scheme_name: str
    score: float
    is_eligible: bool
    confidence: float
    matching_criteria: List[str] = field(default_factory=list)
    missing_criteria: List[str] = field(default_factory=list)
    details: Dict[str, Any] = field(default_factory=dict)
    explanation: Dict[str, Any] = field(default_factory=dict)


class RuleEngine:
    """Engine for evaluating eligibility rules."""
    
    def __init__(self):
        self.operators = {
            Operator.EQ: self._eq,
            Operator.NEQ: self._neq,
            Operator.GT: self._gt,
            Operator.GTE: self._gte,
            Operator.LT: self._lt,
            Operator.LTE: self._lte,
            Operator.IN: self._in,
            Operator.NOT_IN: self._not_in,
            Operator.BETWEEN: self._between,
            Operator.REGEX: self._regex
        }
    
    def evaluate(self, scheme: Dict, user_profile: Dict) -> EligibilityResult:
        """
        Evaluate eligibility for a single scheme.
        
        Args:
            scheme: Scheme document with eligibility_rules
            user_profile: User profile data
            
        Returns:
            EligibilityResult with score and details
        """
        rules = self._parse_rules(scheme.get('eligibility_rules', []))
        
        if not rules:
            # No rules means everyone is eligible
            return EligibilityResult(
                scheme_id=scheme.get('scheme_id', 'unknown'),
                scheme_name=scheme.get('scheme_name', 'Unknown'),
                score=1.0,
                is_eligible=True,
                confidence=1.0,
                matching_criteria=[],
                missing_criteria=[]
            )
        
        total_weight = sum(rule.weight for rule in rules)
        earned_weight = 0.0
        matching = []
        missing = []
        is_eligible = True
        
        for rule in rules:
            user_value = self._get_nested_value(user_profile, rule.field)
            rule_passed = self._evaluate_rule(rule, user_value)
            
            if rule_passed:
                earned_weight += rule.weight
                matching.append(rule.criteria_name)
            else:
                missing.append(rule.criteria_name)
                if rule.mandatory:
                    is_eligible = False
        
        score = earned_weight / total_weight if total_weight > 0 else 0
        confidence = self._calculate_confidence(user_profile, rules)
        
        # A scheme is eligible if:
        # 1. No mandatory rules are violated
        # 2. Score is above threshold (0.8)
        final_eligible = is_eligible and score >= 0.8
        
        return EligibilityResult(
            scheme_id=scheme.get('scheme_id', 'unknown'),
            scheme_name=scheme.get('scheme_name', 'Unknown'),
            score=round(score, 2),
            is_eligible=final_eligible,
            confidence=round(confidence, 2),
            matching_criteria=matching,
            missing_criteria=missing,
            details={
                'rules_evaluated': len(rules),
                'mandatory_passed': is_eligible
            }
        )
    
    def _parse_rules(self, rules_data: List[Dict]) -> List[Rule]:
        """Parse rule dictionaries into Rule objects."""
        rules = []
        for r in rules_data:
            try:
                rules.append(Rule(
                    rule_id=r.get('rule_id', 'unknown'),
                    criteria_name=r.get('criteria_name', 'Unknown Criteria'),
                    field=r.get('field', ''),
                    operator=Operator(r.get('operator', 'eq')),
                    value=r.get('value'),
                    weight=float(r.get('weight', 1.0)),
                    mandatory=bool(r.get('mandatory', False)),
                    description=r.get('description', '')
                ))
            except (ValueError, KeyError) as e:
                print(f"Error parsing rule: {e}")
                continue
        return rules
    
    def _evaluate_rule(self, rule: Rule, user_value: Any) -> bool:
        """Evaluate a single rule against user value."""
        if user_value is None:
            # Missing data - rule fails unless it's not mandatory
            return False
        
        operator_func = self.operators.get(rule.operator)
        if not operator_func:
            print(f"Unknown operator: {rule.operator}")
            return False
        
        try:
            return operator_func(user_value, rule.value)
        except Exception as e:
            print(f"Error evaluating rule {rule.rule_id}: {e}")
            return False
    
    def _get_nested_value(self, data: Dict, field: str) -> Any:
        """Get value from nested dictionary using dot notation."""
        if not field:
            return None
        
        keys = field.split('.')
        value = data
        
        for key in keys:
            if isinstance(value, dict):
                value = value.get(key)
                if value is None:
                    return None
            else:
                return None
        
        return value
    
    # Operator implementations
    def _eq(self, user_val: Any, rule_val: Any) -> bool:
        """Equal comparison (case-insensitive for strings)."""
        if isinstance(user_val, str) and isinstance(rule_val, str):
            return user_val.lower() == rule_val.lower()
        return user_val == rule_val
    
    def _neq(self, user_val: Any, rule_val: Any) -> bool:
        """Not equal comparison."""
        return not self._eq(user_val, rule_val)
    
    def _gt(self, user_val: Any, rule_val: Any) -> bool:
        """Greater than comparison."""
        try:
            return float(user_val) > float(rule_val)
        except (ValueError, TypeError):
            return False
    
    def _gte(self, user_val: Any, rule_val: Any) -> bool:
        """Greater than or equal comparison."""
        try:
            return float(user_val) >= float(rule_val)
        except (ValueError, TypeError):
            return False
    
    def _lt(self, user_val: Any, rule_val: Any) -> bool:
        """Less than comparison."""
        try:
            return float(user_val) < float(rule_val)
        except (ValueError, TypeError):
            return False
    
    def _lte(self, user_val: Any, rule_val: Any) -> bool:
        """Less than or equal comparison."""
        try:
            return float(user_val) <= float(rule_val)
        except (ValueError, TypeError):
            return False
    
    def _in(self, user_val: Any, rule_val: List) -> bool:
        """Check if user value is in rule values."""
        if not isinstance(rule_val, list):
            rule_val = [rule_val]
        
        if isinstance(user_val, str):
            return user_val.lower() in [str(v).lower() for v in rule_val]
        return user_val in rule_val
    
    def _not_in(self, user_val: Any, rule_val: List) -> bool:
        """Check if user value is not in rule values."""
        return not self._in(user_val, rule_val)
    
    def _between(self, user_val: Any, rule_val: List) -> bool:
        """Check if user value is between two values."""
        try:
            if not isinstance(rule_val, list) or len(rule_val) != 2:
                return False
            val = float(user_val)
            return float(rule_val[0]) <= val <= float(rule_val[1])
        except (ValueError, TypeError):
            return False
    
    def _regex(self, user_val: Any, rule_val: str) -> bool:
        """Check if user value matches regex pattern."""
        try:
            return bool(re.match(rule_val, str(user_val)))
        except re.error:
            return False
    
    def _calculate_confidence(self, profile: Dict, rules: List[Rule]) -> float:
        """Calculate confidence based on data completeness."""
        required_fields = set()
        for rule in rules:
            # Get top-level field
            field = rule.field.split('.')[0]
            required_fields.add(field)
        
        if not required_fields:
            return 1.0
        
        available_fields = set(profile.keys())
        coverage = len(available_fields & required_fields) / len(required_fields)
        
        return min(1.0, coverage)
