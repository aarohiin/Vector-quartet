import { useState } from 'react'
import { useTranslation } from 'react-i18next'
import { QueryClient, QueryClientProvider } from 'react-query'
import WelcomeScreen from './components/WelcomeScreen'
import VoiceInterface from './components/VoiceInterface'
import ProfileForm from './components/ProfileForm'
import SchemeList from './components/SchemeList'
import Header from './components/Header'
import { useStore } from './store/useStore'

const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      retry: 2,
      staleTime: 5 * 60 * 1000, // 5 minutes
    },
  },
})

function App() {
  const { t } = useTranslation()
  const [currentScreen, setCurrentScreen] = useState<'welcome' | 'profile' | 'voice' | 'schemes'>('welcome')
  const { userProfile, setUserProfile } = useStore()

  const handleGetStarted = () => {
    if (userProfile) {
      setCurrentScreen('voice')
    } else {
      setCurrentScreen('profile')
    }
  }

  const handleProfileComplete = (profile: any) => {
    setUserProfile(profile)
    setCurrentScreen('voice')
  }

  const handleCheckEligibility = () => {
    setCurrentScreen('schemes')
  }

  const handleBack = () => {
    if (currentScreen === 'schemes') {
      setCurrentScreen('voice')
    } else if (currentScreen === 'voice') {
      setCurrentScreen('welcome')
    } else if (currentScreen === 'profile') {
      setCurrentScreen('welcome')
    }
  }

  return (
    <QueryClientProvider client={queryClient}>
      <div className="min-h-screen bg-gray-50">
        <Header 
          showBack={currentScreen !== 'welcome'} 
          onBack={handleBack}
        />
        
        <main className="container mx-auto px-4 py-6 max-w-md">
          {currentScreen === 'welcome' && (
            <WelcomeScreen onGetStarted={handleGetStarted} />
          )}
          
          {currentScreen === 'profile' && (
            <ProfileForm 
              onComplete={handleProfileComplete}
              initialData={userProfile}
            />
          )}
          
          {currentScreen === 'voice' && (
            <VoiceInterface 
              onCheckEligibility={handleCheckEligibility}
              userProfile={userProfile}
            />
          )}
          
          {currentScreen === 'schemes' && (
            <SchemeList 
              userProfile={userProfile}
              onBack={handleBack}
            />
          )}
        </main>
        
        <footer className="fixed bottom-0 left-0 right-0 bg-white border-t border-gray-200 py-2 px-4 text-center text-xs text-gray-500">
          {t('app.name')} - Government of India Initiative
        </footer>
      </div>
    </QueryClientProvider>
  )
}

export default App
