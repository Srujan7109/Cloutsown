import { useEffect, useRef, useState } from 'react'
import { Link, Outlet } from 'react-router-dom'
import { DEMO_VIDEO_URL, GITHUB_URL, HACKATHON_NAME } from '../siteConfig'
import { prefetchHomePage } from '../prefetch'
import { APP_NAME, ROUTES } from '../paths'
import './landing.css'

function Reveal({ children, className = '' }) {
  const ref = useRef(null)
  const [shown, setShown] = useState(false)
  useEffect(() => {
    const node = ref.current
    if (!node || !('IntersectionObserver' in window)) { setShown(true); return }
    const observer = new IntersectionObserver(([entry]) => {
      if (entry.isIntersecting) { setShown(true); observer.disconnect() }
    }, { rootMargin: '0px 0px -5% 0px' })
    observer.observe(node)
    return () => observer.disconnect()
  }, [])
  return <div ref={ref} className={`landing-reveal ${shown ? 'is-visible' : ''} ${className}`}>{children}</div>
}

function StageIcon({ name }) {
  const paths = {
    idea: <><path d="M9 18h6M10 22h4M8 14c-1.3-1-2-2.5-2-4a6 6 0 1 1 12 0c0 1.5-.7 3-2 4l-1 2H9z"/><path d="M12 2v2M3.5 5.5 5 7M20.5 5.5 19 7"/></>,
    script: <><path d="M6 3h9l4 4v14H6zM15 3v5h4M9 12h7M9 16h7"/></>,
    voice: <><path d="M4 10v4M8 6v12M12 3v18M16 7v10M20 10v4"/></>,
    captions: <><rect x="3" y="5" width="18" height="14" rx="2"/><path d="M7 10h4M13 10h4M7 14h3M12 14h5"/></>,
    video: <><rect x="3" y="5" width="18" height="14" rx="2"/><path d="m10 9 5 3-5 3z"/></>,
    post: <><path d="M4 12h16M12 4l8 8-8 8"/></>,
  }
  return <svg aria-hidden="true" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.7" strokeLinecap="round" strokeLinejoin="round">{paths[name]}</svg>
}

function HeroMedia() {
  const [imageFailed, setImageFailed] = useState(false)
  const [videoFailed, setVideoFailed] = useState(false)
  return <div className="landing-media" aria-label="Preview of a reel production workspace">
    {!videoFailed && DEMO_VIDEO_URL && <video src={DEMO_VIDEO_URL} autoPlay muted loop playsInline aria-label="Cloutsown reel workflow demo" onError={() => setVideoFailed(true)} />}
    {(videoFailed || !DEMO_VIDEO_URL) && !imageFailed && <img src="/media/hero.png" alt="" onError={() => setImageFailed(true)} />}
    {(videoFailed || !DEMO_VIDEO_URL) && imageFailed && <svg className="landing-visual" viewBox="0 0 720 430" role="img" aria-label="Illustration of a reel moving through six production stages"><rect width="720" height="430" rx="28" fill="var(--olive-50)"/><path d="M110 215h500" stroke="var(--olive-300)" strokeWidth="5" strokeDasharray="8 12"/>{['idea','script','voice','captions','video','post'].map((name,i)=><g key={name} transform={`translate(${70+i*105} 155)`}><rect width="82" height="112" rx="18" fill="var(--surface)" stroke="var(--olive-300)"/><g transform="translate(29 25) scale(1.1)" color="var(--olive-700)"><StageIcon name={name}/></g><text x="41" y="91" textAnchor="middle" fill="var(--ink-soft)" fontSize="12">{['Idea','Script','Voice','Captions','Video','Post'][i]}</text></g>)}</svg>}
  </div>
}

export function LandingLayout() { return <><Outlet/><div id="route-announcer" className="sr-only" aria-live="polite" /></> }

function StudioLink({ children, ...props }) {
  return <Link {...props} to={ROUTES.home} onPointerEnter={prefetchHomePage} onFocus={prefetchHomePage}>{children}</Link>
}

export function Landing() {
  const stages = [
    ['idea','Shape an idea','Start from your own prompt or explore story ideas.'],
    ['script','Write a script','Turn the idea into a short, structured script.'],
    ['voice','Make the voiceover','Create narration on your local workflow.'],
    ['captions','Time the captions','Prepare word-timed captions for review.'],
    ['video','Render the reel','Bring narration, captions, and footage together.'],
    ['post','Prepare to post','Review the post kit and manage the schedule yourself.'],
  ]
  const faqs = [
    ['Does Cloutsown post to Instagram for me?','No. You stay in control of posting. Cloutsown prepares the work and helps you track your own schedule and results.'],
    ['Where is my project data stored?','Projects and generated files stay in your local workspace.'],
    ['Can I review the work before a video is made?','Yes. Approval gates let you review the script and video stages before the workflow continues.'],
  ]
  return <div className="landing-site">
    <header className="landing-header"><a className="landing-brand" href="#top" aria-label={`${APP_NAME} home`}><span className="landing-brand-mark">C</span>{APP_NAME}</a><nav aria-label="Main navigation"><a href="#workflow">Workflow</a><a href="#features">Features</a><a href="#faq">FAQ</a></nav><StudioLink className="landing-button landing-button-small">Open the studio <span aria-hidden="true">{"\u2192"}</span></StudioLink></header>
    <main id="top">
      <section className="landing-hero landing-wrap"><div className="landing-hero-copy"><p className="landing-kicker">{HACKATHON_NAME || 'YOUR LOCAL REEL WORKFLOW'}</p><h1>From first idea to a reel <em>ready for you.</em></h1><p className="landing-lede">One calm workspace for shaping stories, making videos, and keeping every publishing decision in your hands.</p><div className="landing-actions"><StudioLink className="landing-button landing-button-primary">Open the studio <span aria-hidden="true">{"\u2192"}</span></StudioLink><a className="landing-button landing-button-quiet" href="#workflow">See how it works</a></div><p className="landing-local"><span aria-hidden="true">o</span> Local workspace | You approve each stage</p></div><Reveal className="landing-hero-art"><HeroMedia/><div className="landing-float-card"><span className="landing-float-dot"/> Script approved <small>Ready for the next step</small></div></Reveal></section>
      <section className="landing-trust"><div className="landing-wrap landing-trust-inner"><span>YOUR STORIES</span><i/><span>YOUR APPROVALS</span><i/><span>YOUR PUBLISHING CHOICE</span></div></section>
      <section className="landing-section landing-wrap" id="workflow"><Reveal><p className="landing-kicker">A CLEAR PATH FROM START TO FINISH</p><h2>Six small steps. <em>One finished reel.</em></h2><p className="landing-section-intro">Move through a guided workflow, with review points that keep you in charge.</p></Reveal><div className="landing-stages">{stages.map(([icon,title,copy],i)=><Reveal className="landing-stage" key={icon}><span className="landing-stage-number">0{i+1}</span><span className="landing-stage-icon"><StageIcon name={icon}/></span><h3>{title}</h3><p>{copy}</p></Reveal>)}</div><div className="landing-approval"><span className="landing-approval-icon">OK</span><div><strong>Your approval comes first.</strong><p>Review the script before voice and video work begins. Check the finished render before it enters your post kit.</p></div></div></section>
      <section className="landing-feature-band" id="features"><div className="landing-wrap landing-feature-grid"><Reveal><p className="landing-kicker">MADE FOR A CREATOR'S REAL WORK</p><h2>Less juggling.<br/><em>More making.</em></h2><p className="landing-section-intro">Keep the pieces of a short-form video together and see what needs your attention next.</p></Reveal><Reveal><ul className="landing-feature-list"><li><b>01</b><span><strong>Ideas with a next step</strong><small>Keep a prompt, script, and project together.</small></span></li><li><b>02</b><span><strong>Progress you can see</strong><small>Know what is waiting, running, or ready.</small></span></li><li><b>03</b><span><strong>A post kit when you need it</strong><small>Collect captions, tags, and schedule details.</small></span></li><li><b>04</b><span><strong>Your results, your record</strong><small>Enter performance numbers yourself.</small></span></li></ul></Reveal></div></section>
      <section className="landing-section landing-control landing-wrap"><Reveal><div className="landing-control-mark" aria-hidden="true">?</div><p className="landing-kicker">LOCAL BY DESIGN</p><h2>Your workspace stays <em>yours.</em></h2><p className="landing-section-intro">Cloutsown runs as a local workspace. You choose what to make, review each output, and decide when and where to publish.</p><StudioLink className="landing-text-link">Go to the workspace <span aria-hidden="true">{"\u2192"}</span></StudioLink></Reveal></section>
      <section className="landing-roadmap"><div className="landing-wrap landing-roadmap-inner"><div><p className="landing-kicker">WHAT'S NEXT</p><h2>Built to grow with your process.</h2><p>Start with the tools available today. More ways to shape your own footage are planned for a later step.</p></div><span className="landing-roadmap-tag">IN PROGRESS <i/></span></div></section>
      <section className="landing-section landing-wrap landing-faq" id="faq"><Reveal><p className="landing-kicker">GOOD TO KNOW</p><h2>Questions, <em>answered.</em></h2></Reveal><div className="landing-faq-list">{faqs.map(([q,a])=><details key={q}><summary>{q}<span aria-hidden="true">+</span></summary><p>{a}</p></details>)}</div></section>
      <section className="landing-cta"><div className="landing-wrap landing-cta-inner"><div><p className="landing-kicker">READY WHEN YOU ARE</p><h2>Make the next idea <em>real.</em></h2><p>Your workspace is ready for the story you want to tell.</p></div><StudioLink className="landing-button landing-button-light">Open the studio <span aria-hidden="true">{"\u2192"}</span></StudioLink></div></section>
    </main>
    <footer className="landing-footer"><div className="landing-wrap landing-footer-inner"><a className="landing-brand" href="#top"><span className="landing-brand-mark">C</span>{APP_NAME}</a><span>Made for thoughtful, owner-led storytelling.</span><div className="landing-footer-links">{GITHUB_URL && <a href={GITHUB_URL} target="_blank" rel="noreferrer">GitHub</a>}<a href="#top">Back to top ^</a></div></div></footer>
  </div>
}
