import { useTranslation } from 'react-i18next'

interface HeaderProps {
  showBack?: boolean
  onBack?: () => void
}

export default function Header({ showBack, onBack }: HeaderProps) {
  const { t, i18n } = useTranslation()

  const toggleLanguage = () => {
    const newLang = i18n.language === 'hi' ? 'en' : 'hi'
    i18n.changeLanguage(newLang)
  }

  return (
    <header className="bg-primary-600 text-white py-4 px-4 safe-area-top">
      <div className="flex items-center justify-between max-w-md mx-auto">
        <div className="flex items-center gap-2">
          {showBack && (
            <button 
              onClick={onBack}
              className="p-2 -ml-2 rounded-full hover:bg-primary-700 transition-colors"
              aria-label="Go back"
            >
              <svg className="w-6 h-6" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M15 19l-7-7 7-7" />
              </svg>
            </button>
          )}
          <div>
            <h1 className="text-lg font-bold">{t('app.name')}</h1>
            <p className="text-xs text-primary-200">{t('app.tagline')}</p>
          </div>
        </div>
        
        <button
          onClick={toggleLanguage}
          className="px-3 py-1 text-sm bg-primary-700 rounded-full hover:bg-primary-800 transition-colors"
        >
          {i18n.language === 'hi' ? 'English' : 'हिंदी'}
        </button>
      </div>
    </header>
  )
}
