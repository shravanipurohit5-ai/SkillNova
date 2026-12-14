function Hero({ onExploreProjects, onMeetAssistant }) {
  return (
    <section className="hero" id="home">
      <p className="eyebrow">For school, college &amp; engineering students</p>
      <h1>SkillNova AI</h1>
      <p className="tagline">Discover. Learn. Build. Upgrade.</p>
      <p className="hero-description">
        Explore guided projects, find the right tutorials, follow the latest
        AI &amp; ML updates, and get help from an AI learning assistant —
        in English, Marathi, and Hindi.
      </p>
      <div className="hero-actions">
        <a className="button button-primary" href="#projects" onClick={onExploreProjects}>Explore Projects</a>
        <a className="button button-secondary" href="#ai-assistant" onClick={onMeetAssistant}>Meet AI Assistant</a>
      </div>
    </section>
  )
}

export default Hero
