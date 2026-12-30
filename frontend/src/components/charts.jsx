import { Bar, BarChart, CartesianGrid, Legend, Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'

export const TEAL = '#00897b', RUST = '#c2571a', IRIS = '#4f63c6', AMBER = '#e89a5b', SLATE = '#64737c'
const axis = { tick: { fill: '#64737c', fontSize: 12.5 }, tickLine: false, axisLine: false }

function Tip({ active, payload, label, format }) {
  if (!active || !payload?.length) return null
  return (
    <div className="rounded-md border border-line bg-white px-3 py-2 text-[13px]">
      <p className="mb-1 font-semibold text-ink">{label}</p>
      {payload.map((p) => (
        <p key={p.name} className="flex items-center gap-2"><span className="h-2.5 w-2.5 rounded-sm" style={{ background: p.color }} />
          <span className="flex-1">{p.name}</span><b className="ml-3 font-semibold text-ink">{format(p.value)}</b></p>
      ))}
    </div>
  )
}
const legend = <Legend align="left" verticalAlign="top" height={32} iconType="square" iconSize={10} itemSorter={null}
  formatter={(v) => <span className="text-[13px] text-body">{v}</span>} />

/** series = [{ key, name, color, dashed }] */
export function Lines({ data, x, series, format, tick = format, height = 250, domain }) {
  return (
    <ResponsiveContainer width="100%" height={height}>
      <LineChart data={data} margin={{ top: 4, right: 14, left: 0, bottom: 0 }} accessibilityLayer>
        <CartesianGrid vertical={false} stroke="#e8edef" />
        <XAxis dataKey={x} {...axis} padding={{ left: 14, right: 14 }} />
        <YAxis {...axis} tickFormatter={tick} width={66} domain={domain} />
        <Tooltip content={<Tip format={format} />} cursor={{ stroke: '#b8c4c9' }} />
        {series.length > 1 && legend}
        {series.map((s) => <Line key={s.key} dataKey={s.key} name={s.name} stroke={s.color} strokeWidth={2} strokeDasharray={s.dashed ? '5 4' : undefined}
          dot={{ r: 3.5, fill: s.color, strokeWidth: 0 }} activeDot={{ r: 5 }} isAnimationActive={false} />)}
      </LineChart>
    </ResponsiveContainer>
  )
}

export function Bars({ data, x, series, format, tick = format, height = 250, stacked, horizontal, labelWidth = 120, domain }) {
  const category = <XAxis dataKey={x} {...axis} />
  return (
    <ResponsiveContainer width="100%" height={height}>
      <BarChart data={data} layout={horizontal ? 'vertical' : 'horizontal'} margin={{ top: 4, right: 14, left: 0, bottom: 0 }} barGap={2} accessibilityLayer>
        <CartesianGrid vertical={!!horizontal} horizontal={!horizontal} stroke="#e8edef" />
        {horizontal ? <XAxis type="number" {...axis} tickFormatter={tick} domain={domain} /> : category}
        {horizontal ? <YAxis type="category" dataKey={x} {...axis} width={labelWidth} /> : <YAxis {...axis} tickFormatter={tick} width={66} domain={domain} />}
        <Tooltip content={<Tip format={format} />} cursor={{ fill: '#f3f6f6' }} />
        {series.length > 1 && legend}
        {series.map((s, i) => <Bar key={s.key} dataKey={s.key} name={s.name} fill={s.color} maxBarSize={22} stackId={stacked ? 'a' : undefined}
          stroke={stacked ? '#fff' : undefined} strokeWidth={stacked ? 2 : 0} isAnimationActive={false}
          radius={stacked && i < series.length - 1 ? 0 : horizontal ? [0, 4, 4, 0] : [4, 4, 0, 0]} />)}
      </BarChart>
    </ResponsiveContainer>
  )
}
