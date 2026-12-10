// The photo or sampled video frames shown above a verdict.

export default function AnalyzedMedia({ kind, urls }) {
  const sources = (Array.isArray(urls) ? urls : []).filter(Boolean)
  if (sources.length === 0) return null

  const video = kind === 'video'
  const label = video ? 'Analyzed video' : 'Analyzed image'

  return (
    <div className="analyzed-photo-wrap">
      <span className="analyzed-photo-label">{label}</span>
      {video && sources.length > 1 ? (
        <div className="video-frame-row">
          {sources.map((src, index) => (
            <img
              key={`${index}-${src.slice(-24)}`}
              src={src}
              alt={`Sampled frame ${index + 1} of ${sources.length}`}
              className="video-frame-img"
            />
          ))}
        </div>
      ) : (
        <img
          src={sources[0]}
          alt={video ? 'Sampled video frame' : 'The image submitted for analysis'}
          className="analyzed-photo-img"
        />
      )}
    </div>
  )
}
