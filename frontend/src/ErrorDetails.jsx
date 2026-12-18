import { useState } from 'react'

const chunkFailure = error => /Failed to fetch dynamically imported module|Importing a module script failed/i.test(error?.message || '')

export function ErrorDetails({ error, componentStack }) {
  const [copied, setCopied] = useState(false)
  const details = [error?.name || 'Error', error?.message || 'Unknown error', ...(error?.stack || '').split('\n').slice(0, 10), componentStack || ''].filter(Boolean).join('\n')
  const chunk = chunkFailure(error)
  return <>
    {chunk && <p role="alert">A page file failed to load. Reload this page and try again.</p>}
    {import.meta.env.DEV
      ? <details open className="error-details"><summary>Error details</summary><pre>{details}</pre></details>
      : <button type="button" onClick={async () => {
        try { await navigator.clipboard.writeText(details); setCopied(true) } catch { setCopied(false) }
      }}>{copied ? 'Error details copied' : 'Copy error details'}</button>}
    {chunk && <button type="button" onClick={() => window.location.reload()}>Reload</button>}
  </>
}
