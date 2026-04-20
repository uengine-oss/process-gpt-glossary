import type { RequestHeaders } from '@/services/api'

const buildHeaders = (): RequestHeaders => {
  return {
    Accept: 'application/json',
  }
}

export function useSessionStore() {
  return {
    getHeaders(): RequestHeaders {
      return buildHeaders()
    },
  }
}
