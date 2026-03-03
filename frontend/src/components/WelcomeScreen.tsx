import { useTranslation } from 'react-i18next'

interface WelcomeScreenProps {
  onGetStarted: () => void
}

export default function WelcomeScreen({ onGetStarted }: WelcomeScreenProps) {
  const { t } = useTranslation()

  return (
    <div className="flex flex-col items-center justify-center min-h-[60vh] text-center">
      <div className="mb-8">
        <div className="w-24 h-24 mx-auto mb-6 bg-gradient-to-br from-saffron-400 to-saffron-600 rounded-2xl flex items-center justify-center shadow-lg">
          <svg className="w-12 h-12 text-white" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19 11a7 7 0 01-7 7m0 0a7 7 0 01-7-7m7 7v4m0 0H8m4 0h4m-4-8a3 3 0 01-3-3V5a3 3 0 116 0v6a3 3 0 01-3 3z" />
          </svg>
        </div>
        <h2 className="text-2xl font-bold text-gray-900 mb-2">{t('welcome.title')}</h2>
        <p className="text-gray-600 max-w-xs mx-auto">{t('welcome.subtitle')}</p>
      </div>

      <div className="space-y-4 w-full max-w-xs">
        <button
          onClick={onGetStarted}
          className="w-full btn-primary text-lg py-4"
        >
          {t('welcome.startButton')}
        </button>
      </div>

      <div className="mt-12 grid grid-cols-3 gap-4 text-center">
        <div className="p-3">
          <div className="text-2xl mb-1">🎙️</div>
          <p className="text-xs text-gray-600">Voice First</p>
        </div>
        <div className="p-3">
          <div className="text-2xl mb-1">🇮🇳</div>
          <p className="text-xs text-gray-600">Made for India</p>
        </div>
        <div className="p-3">
          <div className="text-2xl mb-1">🤖</div>
          <p className="text-xs text-gray-600">AI Powered</p>
        </div>
      </div>
    </div>
  )
}
