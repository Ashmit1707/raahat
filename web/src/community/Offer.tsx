import CommunityForm from './CommunityForm'

export default function Offer({ lang }: { lang: 'en' | 'hi' }) {
  return <CommunityForm lang={lang} mode="offer" />
}
