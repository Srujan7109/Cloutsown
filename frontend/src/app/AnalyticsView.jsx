import { formatSeconds } from './format'

function Metric({ title, value }) { return <div className="metric"><span>{title}</span><strong>{value}</strong></div> }
function Bar({ name, count, max }) { return <div className="bar-row"><span title={name}>{name}</span><div aria-label={`${count} of ${max}`}><i style={{ width: `${count / max * 100}%` }}/></div><b>{count}</b></div> }

export function Analytics({ data, loading }) {
  if (loading && !data) return <p className="empty">Loading performance...</p>
  if (!data) return <p className="empty">Performance data will appear when it is available.</p>
  const perDay = Array.isArray(data.per_day) ? data.per_day : []
  const byGenre = data.by_genre && typeof data.by_genre === 'object' ? data.by_genre : {}
  const genreResults = data.genre_results && typeof data.genre_results === 'object' ? data.genre_results : {}
  const reelsPerWeek = Array.isArray(data.reels_per_week) ? data.reels_per_week : []
  const max = Math.max(1, ...perDay.map(item => item.count || 0))
  const genreMax = Math.max(1, ...Object.values(byGenre).map(value => Number(value) || 0))
  const totals = data.totals || {}
  const hasResults = (Array.isArray(data.reels) && data.reels.length > 0) || Object.keys(genreResults).length > 0 || reelsPerWeek.length > 0 || Object.values(totals).some(value => Number(value) > 0)
  if (!hasResults) return <p className="empty">No owner-entered results yet.</p>
  return <div className="analytics-content"><p className="note">Numbers are typed by the owner. Cloutsown does not read Instagram.</p>
    <div className="metrics">{['views', 'likes', 'comments', 'shares', 'saves'].map(key => <Metric key={key} title={`Total ${key}`} value={totals[key] || 0}/>)}</div>
    <div className="chart-grid"><div className="chart"><h3>Projects by genre</h3>{Object.entries(byGenre).length ? Object.entries(byGenre).map(([name, count]) => <Bar key={name} name={name} count={count} max={genreMax}/>) : <p className="empty">No genre data yet.</p>}</div><div className="chart"><h3>Reels per day | last 14 days</h3><div className="day-bars">{perDay.map(item => <div key={item.date} title={`${item.date}: ${item.count}`}><i style={{ height: `${Math.max(5, item.count / max * 100)}%` }}/><small>{item.date?.slice(8)}</small></div>)}</div>{!perDay.length && <p className="empty">No daily data yet.</p>}</div></div>
    <div className="chart-grid"><div className="chart"><h3>Average views and watch time by genre</h3>{Object.entries(genreResults).length ? Object.entries(genreResults).map(([genre, item]) => <p key={genre}>{genre}: {item.average_views} views | {formatSeconds(item.average_watch_sec)} average watch</p>) : <p className="empty">No genre averages yet.</p>}</div><div className="chart"><h3>Best and worst by views</h3><p>Best: {data.best_reel?.hook || 'No data yet'} ({data.best_reel?.views ?? 0})</p><p>Worst: {data.worst_reel?.hook || 'No data yet'} ({data.worst_reel?.views ?? 0})</p><h3>Reels per week</h3>{reelsPerWeek.length ? reelsPerWeek.map(item => <Bar key={item.week} name={item.week} count={item.count} max={Math.max(1, ...reelsPerWeek.map(row => row.count || 0))}/>) : <p className="empty">No weekly data yet.</p>}</div></div>
    <div className="chart"><h3>Per reel</h3>{(Array.isArray(data.reels) ? data.reels : []).length ? data.reels.map(row => <p key={row.id}>{row.hook}: {row.views ?? 0} views | {row.likes ?? 0} likes | {row.comments ?? 0} comments | {row.shares ?? 0} shares | {row.saves ?? 0} saves</p>) : <p className="empty">No reel results yet.</p>}</div>
  </div>
}
