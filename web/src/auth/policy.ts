export type CoordinatorRoute = '#dashboard' | '#handover' | '#coordinator'

export function coordinatorReturn(value: unknown): CoordinatorRoute {
  return value === '#dashboard' || value === '#handover' || value === '#coordinator'
    ? value : '#dashboard'
}

export function isOAuthCallback(search: string): boolean {
  const params = new URLSearchParams(search)
  return params.has('code') || params.has('error')
}

export function isCoordinator(profile: Record<string, unknown>, now = Date.now() / 1000): boolean {
  const groups = profile['cognito:groups']
  return Array.isArray(groups) && groups.includes('coordinators')
    && profile.token_use === 'id' && typeof profile.exp === 'number' && profile.exp > now
}

export function cognitoConfig(issuer: unknown, clientId: unknown, domain: unknown) {
  if (typeof issuer !== 'string' || typeof clientId !== 'string' || typeof domain !== 'string') return null
  const match = /^https:\/\/cognito-idp\.([a-z0-9-]+)\.amazonaws\.com\/([a-z0-9-]+_[A-Za-z0-9]+)$/.exec(issuer)
  if (!match || !match[2].startsWith(match[1] + '_') || !/^[a-z0-9]{20,128}$/.test(clientId)) return null
  const host = new RegExp('^https://[a-z0-9-]+\\.auth\\.' + match[1] + '\\.amazoncognito\\.com$')
  if (!host.test(domain)) return null
  return { issuer, clientId, domain }
}
