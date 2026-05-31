import fs from 'node:fs'
import path from 'node:path'

type BrandReport = {
  brand: {
    name: string
    domain: string
    description: string
  }
  visualIdentity: {
    colors: {
      palette: string[]
      primary: string | null
    }
  }
  brandVoice: {
    tone: string[]
    keyThemes: string[]
  }
  positioning: {
    strategyType: string
    targetAudience: string
    valueProposition: string
  }
  coherenceScore: {
    overall: number
    contradictions: string[]
  }
}

function loadReports(): BrandReport[] {
  const reportsDir = path.join(process.cwd(), '..', 'data', 'reports')
  return fs
    .readdirSync(reportsDir)
    .filter((file) => file.endsWith('.json'))
    .map((file) => JSON.parse(fs.readFileSync(path.join(reportsDir, file), 'utf8')) as BrandReport)
    .sort((a, b) => b.coherenceScore.overall - a.coherenceScore.overall)
}

export default function Home() {
  const reports = loadReports()

  return (
    <main className="shell">
      <section className="hero">
        <div className="eyebrow">Open-source brand intelligence</div>
        <h1>Reverse-engineered brand DNA reports.</h1>
        <p className="lede">
          Browse visual systems, voice patterns, positioning strategy, and coherence scores extracted from public product websites.
        </p>
      </section>

      <section className="grid" aria-label="Brand reports">
        {reports.map((report) => {
          const primary = report.visualIdentity.colors.primary ?? '#8b5cf6'
          return (
            <article className="card" key={report.brand.domain} style={{ '--brand-color': primary } as React.CSSProperties}>
              <div className="score">{report.coherenceScore.overall}</div>
              <div>
                <h2>{report.brand.name}</h2>
                <p className="meta">{report.brand.description}</p>
              </div>
              <div className="palette" role="img" aria-label={`${report.brand.name} palette`}>
                {report.visualIdentity.colors.palette.map((color) => (
                  <span className="swatch" key={color} style={{ background: color }} title={color} />
                ))}
              </div>
              <div className="pillRow">
                {[report.positioning.strategyType, ...report.brandVoice.tone, ...report.brandVoice.keyThemes].map((label) => (
                  <span className="pill" key={label}>{label}</span>
                ))}
              </div>
              <p className="meta">Audience: {report.positioning.targetAudience}</p>
              {report.coherenceScore.contradictions.length > 0 ? (
                <p className="meta">Risk: {report.coherenceScore.contradictions[0]}</p>
              ) : (
                <p className="meta">No baseline contradictions detected.</p>
              )}
            </article>
          )
        })}
      </section>
    </main>
  )
}
