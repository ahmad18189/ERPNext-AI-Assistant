import {
  Bar,
  BarChart,
  CartesianGrid,
  Legend,
  Line,
  LineChart,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
  Cell,
} from "recharts";
import type { ChartPayload } from "@/api/client";

const COLORS = ["#2563eb", "#38bdf8", "#10b981", "#f59e0b", "#8b5cf6", "#ef4444"];

export function ChartRenderer({ chart }: { chart: ChartPayload }) {
  const labels = chart.data?.labels || [];
  const datasets = chart.data?.datasets || [];
  const values = datasets[0]?.data || [];
  const data = labels.map((label, i) => {
    const row: Record<string, string | number> = { name: label };
    datasets.forEach((dataset) => {
      const key = dataset.label?.trim() || chart.title || "value";
      row[key] = dataset.data[i] ?? 0;
    });
    if (datasets.length === 0) {
      row.value = values[i] ?? 0;
    }
    return row;
  });

  if (chart.chart_type === "kpi") {
    const val = values[0] ?? 0;
    return (
      <div className="rounded-2xl border border-border bg-surface-card p-6 text-center shadow-lg shadow-black/10">
        <p className="text-sm text-slate-400">{chart.title}</p>
        <p className="mt-2 text-4xl font-bold text-accent-muted">{val.toLocaleString()}</p>
      </div>
    );
  }

  if (chart.chart_type === "pie") {
    return (
      <div className="h-64 w-full">
        <ResponsiveContainer>
          <PieChart>
            <Pie data={data} dataKey="value" nameKey="name" cx="50%" cy="50%" outerRadius={80} label>
              {data.map((_, i) => (
                <Cell key={i} fill={COLORS[i % COLORS.length]} />
              ))}
            </Pie>
            <Tooltip />
            <Legend />
          </PieChart>
        </ResponsiveContainer>
      </div>
    );
  }

  if (chart.chart_type === "line") {
    return (
      <div className="h-64 w-full">
        <ResponsiveContainer>
          <LineChart data={data}>
            <CartesianGrid strokeDasharray="3 3" stroke="#243247" />
            <XAxis dataKey="name" stroke="#94a3b8" />
            <YAxis stroke="#94a3b8" />
            <Tooltip />
            {datasets.length > 0 ? (
              datasets.map((dataset, index) => (
                <Line
                  key={dataset.label}
                  type="monotone"
                  dataKey={dataset.label}
                  stroke={COLORS[index % COLORS.length]}
                  strokeWidth={2}
                />
              ))
            ) : (
              <Line type="monotone" dataKey="value" stroke="#2563eb" strokeWidth={2} />
            )}
            <Legend />
          </LineChart>
        </ResponsiveContainer>
      </div>
    );
  }

  return (
    <div className="h-64 w-full">
      <ResponsiveContainer>
        <BarChart data={data}>
          <CartesianGrid strokeDasharray="3 3" stroke="#243247" />
          <XAxis dataKey="name" stroke="#94a3b8" />
          <YAxis stroke="#94a3b8" />
          <Tooltip />
          {datasets.length > 0 ? (
            datasets.map((dataset, index) => (
              <Bar key={dataset.label} dataKey={dataset.label} fill={COLORS[index % COLORS.length]} />
            ))
          ) : (
            <Bar dataKey="value" fill="#2563eb" />
          )}
          <Legend />
        </BarChart>
      </ResponsiveContainer>
    </div>
  );
}
