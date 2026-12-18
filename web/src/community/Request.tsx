import CommunityForm from './CommunityForm'

export default function Request({ lang }: { lang: 'en' | 'hi' }) {
  return <CommunityForm lang={lang} mode="request" />
}
