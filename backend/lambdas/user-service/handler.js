/**
 * User Service Lambda for Bharat Sewa Assistant
 * Handles user profile CRUD operations
 */

const { DynamoDBClient } = require('@aws-sdk/client-dynamodb');
const { DynamoDBDocumentClient, PutCommand, GetCommand, QueryCommand, UpdateCommand } = require('@aws-sdk/lib-dynamodb');
const { Logger } = require('@aws-lambda-powertools/logger');
const { Tracer } = require('@aws-lambda-powertools/tracer');
const { Metrics, MetricUnits } = require('@aws-lambda-powertools/metrics');

// Initialize utilities
const logger = new Logger({ serviceName: 'user-service' });
const tracer = new Tracer({ serviceName: 'user-service' });
const metrics = new Metrics({ namespace: 'BharatSewa' });

// Initialize DynamoDB client
const dynamodbClient = tracer.captureAWSv3Client(new DynamoDBClient({}));
const docClient = DynamoDBDocumentClient.from(dynamodbClient);

const TABLE_NAME = process.env.DYNAMODB_TABLE || 'bharat-sewa-dev-users';

/**
 * Generate unique ID
 */
function generateId() {
  return `usr_${Date.now()}_${Math.random().toString(36).substr(2, 9)}`;
}

/**
 * Validate user profile
 */
function validateProfile(profile) {
  const required = ['phone_number'];
  const missing = required.filter(field => !profile[field]);
  
  if (missing.length > 0) {
    throw new Error(`Missing required fields: ${missing.join(', ')}`);
  }
  
  // Validate phone number format (Indian)
  const phoneRegex = /^\d{10}$/;
  if (!phoneRegex.test(profile.phone_number)) {
    throw new Error('Invalid phone number format. Must be 10 digits.');
  }
  
  return true;
}

/**
 * Create new user profile
 */
async function createUser(body) {
  const timestamp = new Date().toISOString();
  const userId = body.user_id || generateId();
  
  validateProfile(body);
  
  const item = {
    PK: `USER#${userId}`,
    SK: `PROFILE#${timestamp}`,
    user_id: userId,
    phone_number: body.phone_number,
    profile_data: {
      age: body.age || null,
      gender: body.gender || null,
      income_annual: body.income_annual || null,
      location: body.location || {},
      occupation: body.occupation || null,
      education: body.education || null,
      caste_category: body.caste_category || null,
      disability: body.disability || false,
      marital_status: body.marital_status || null
    },
    created_at: timestamp,
    updated_at: timestamp
  };
  
  await docClient.send(new PutCommand({
    TableName: TABLE_NAME,
    Item: item
  }));
  
  metrics.addMetric('UserCreated', MetricUnits.Count, 1);
  
  return {
    statusCode: 201,
    body: JSON.stringify({
      user_id: userId,
      message: 'User created successfully',
      created_at: timestamp
    })
  };
}

/**
 * Get user profile
 */
async function getUser(userId) {
  const result = await docClient.send(new QueryCommand({
    TableName: TABLE_NAME,
    KeyConditionExpression: 'PK = :pk',
    ExpressionAttributeValues: {
      ':pk': `USER#${userId}`
    },
    ScanIndexForward: false,
    Limit: 1
  }));
  
  if (!result.Items || result.Items.length === 0) {
    return {
      statusCode: 404,
      body: JSON.stringify({ error: 'User not found' })
    };
  }
  
  const user = result.Items[0];
  
  return {
    statusCode: 200,
    body: JSON.stringify({
      user_id: user.user_id,
      phone_number: user.phone_number,
      profile_data: user.profile_data,
      created_at: user.created_at,
      updated_at: user.updated_at
    })
  };
}

/**
 * Update user profile
 */
async function updateUser(userId, body) {
  const timestamp = new Date().toISOString();
  
  // Get current profile
  const current = await docClient.send(new QueryCommand({
    TableName: TABLE_NAME,
    KeyConditionExpression: 'PK = :pk',
    ExpressionAttributeValues: {
      ':pk': `USER#${userId}`
    },
    ScanIndexForward: false,
    Limit: 1
  }));
  
  if (!current.Items || current.Items.length === 0) {
    return {
      statusCode: 404,
      body: JSON.stringify({ error: 'User not found' })
    };
  }
  
  const existingItem = current.Items[0];
  
  // Merge profile data
  const updatedProfile = {
    ...existingItem.profile_data,
    ...body
  };
  
  // Create new version
  const item = {
    ...existingItem,
    SK: `PROFILE#${timestamp}`,
    profile_data: updatedProfile,
    updated_at: timestamp
  };
  
  await docClient.send(new PutCommand({
    TableName: TABLE_NAME,
    Item: item
  }));
  
  metrics.addMetric('UserUpdated', MetricUnits.Count, 1);
  
  return {
    statusCode: 200,
    body: JSON.stringify({
      user_id: userId,
      message: 'User updated successfully',
      updated_at: timestamp
    })
  };
}

/**
 * Get user by phone number
 */
async function getUserByPhone(phoneNumber) {
  const result = await docClient.send(new QueryCommand({
    TableName: TABLE_NAME,
    IndexName: 'PhoneIndex',
    KeyConditionExpression: 'phone_number = :phone',
    ExpressionAttributeValues: {
      ':phone': phoneNumber
    },
    Limit: 1
  }));
  
  if (!result.Items || result.Items.length === 0) {
    return {
      statusCode: 404,
      body: JSON.stringify({ error: 'User not found' })
    };
  }
  
  const user = result.Items[0];
  
  return {
    statusCode: 200,
    body: JSON.stringify({
      user_id: user.user_id,
      phone_number: user.phone_number,
      profile_data: user.profile_data
    })
  };
}

/**
 * Main Lambda handler
 */
exports.handler = async (event, context) => {
  logger.info('Event received', { event });
  
  const httpMethod = event.httpMethod;
  const path = event.path;
  const pathParameters = event.pathParameters || {};
  const queryParameters = event.queryStringParameters || {};
  
  let body = {};
  if (event.body) {
    try {
      body = JSON.parse(event.body);
    } catch (e) {
      return {
        statusCode: 400,
        body: JSON.stringify({ error: 'Invalid JSON in request body' })
      };
    }
  }
  
  try {
    // Route requests
    if (path === '/v1/users' && httpMethod === 'POST') {
      return await createUser(body);
    }
    
    if (path.startsWith('/v1/users/') && httpMethod === 'GET') {
      const userId = pathParameters.userId || path.split('/')[3];
      return await getUser(userId);
    }
    
    if (path.startsWith('/v1/users/') && httpMethod === 'PUT') {
      const userId = pathParameters.userId || path.split('/')[3];
      return await updateUser(userId, body);
    }
    
    if (path === '/v1/users/lookup' && httpMethod === 'GET') {
      const phone = queryParameters.phone;
      if (!phone) {
        return {
          statusCode: 400,
          body: JSON.stringify({ error: 'Phone number required' })
        };
      }
      return await getUserByPhone(phone);
    }
    
    return {
      statusCode: 404,
      body: JSON.stringify({ error: 'Not found' })
    };
    
  } catch (error) {
    logger.error('Error processing request', { error });
    metrics.addMetric('Error', MetricUnits.Count, 1);
    
    return {
      statusCode: error.message.includes('Missing') || error.message.includes('Invalid') ? 400 : 500,
      body: JSON.stringify({ error: error.message })
    };
  }
};
