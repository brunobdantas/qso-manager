// Placeholder shapes shown while data loads, instead of blank screens.
interface SkeletonProps {
  width?: number | string
  height?: number | string
  radius?: number | string
  className?: string
}

export function Skeleton({
  width = '100%',
  height = 14,
  radius,
  className = '',
}: SkeletonProps) {
  return (
    <span
      className={'u-skel ' + className}
      style={{ width, height, borderRadius: radius }}
      aria-hidden="true"
    />
  )
}

export function SkeletonRows({
  rows = 6,
  label = 'Carregando…',
}: {
  rows?: number
  label?: string
}) {
  return (
    <div className="u-skel-rows" role="status" aria-label={label}>
      {Array.from({ length: rows }, (_, i) => (
        <div key={i} className="u-skel-row">
          <Skeleton width={18} height={18} radius={5} />
          <Skeleton width={`${28 + ((i * 17) % 30)}%`} />
          <Skeleton width={`${14 + ((i * 11) % 20)}%`} />
          <Skeleton width="12%" />
        </div>
      ))}
      <span className="u-sr">{label}</span>
    </div>
  )
}
