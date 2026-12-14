const FEATURES = [
  {
    id: 'projects',
    icon: '🚀',
    title: 'Projects',
    description:
      'Discover beginner to advanced projects in ML, AI, Python, Java, web and Android — with prerequisites and dataset suggestions.',
  },
  {
    id: 'tutorials',
    icon: '▶️',
    title: 'Tutorials',
    description:
      'Find relevant video tutorials with channel and date details, plus related documentation and GitHub repositories.',
  },
  {
    id: 'techpulse',
    icon: '📡',
    title: 'TechPulse',
    description:
      'Stay current with new AI and ML updates, Python libraries, frameworks and tools — explained in student-friendly language.',
  },
  {
    id: 'ai-assistant',
    icon: '🤖',
    title: 'AI Assistant',
    description:
      'Ask questions, understand code, practice with exercises, and build step-by-step plans — in English, Marathi, or Hindi.',
  },
]

function FeatureGrid() {
  return (
    <section className="features" aria-label="Platform highlights">
      {FEATURES.map((feature) => (
        <article className="feature-card" id={feature.id} key={feature.id}>
          <span className="feature-icon" aria-hidden="true">{feature.icon}</span>
          <h2>{feature.title}</h2>
          <p>{feature.description}</p>
        </article>
      ))}
    </section>
  )
}

export default FeatureGrid
