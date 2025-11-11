import { useQuery } from '@tanstack/react-query'

export function useBalance() {
  // Since we removed authentication, return a default balance
  const {
    data,
    error,
    refetch,
  } = useQuery({
    queryKey: ['balance'],
    queryFn: async () => ({ balance: '999.99' }), // Default balance
    staleTime: 30000,
    gcTime: 5 * 60 * 1000,
    refetchOnWindowFocus: true,
    refetchOnMount: true,
  })

  return {
    balance: data?.balance || '999.99',
    error,
    refreshBalance: refetch,
  }
}
