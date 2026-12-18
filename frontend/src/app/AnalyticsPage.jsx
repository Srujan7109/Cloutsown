import { useEffect } from 'react'
import { Analytics } from './AnalyticsView'
import { useAppContext } from './AppContext'

export function AnalyticsPage() {
  const { analytics, analyticsError, loading, loadAnalytics, error, offline, retryToken } = useAppContext()
  useEffect(() => { if (!offline) loadAnalytics() }, [loadAnalytics, offline, retryToken])
  return <><div className="page-title"><span className="eyebrow">OWNER-ENTERED RESULTS</span><h1 tabIndex="-1">Analytics</h1></div>
    {analyticsError && !error && !offline && <p className="inline-error" role="alert">{analyticsError}</p>}<Analytics data={analytics} loading={loading}/>
  </>
}
