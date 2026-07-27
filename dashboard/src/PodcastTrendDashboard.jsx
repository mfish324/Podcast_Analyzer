import React, { useState, useEffect } from 'react';
import { LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, Legend, ResponsiveContainer, BarChart, Bar, RadarChart, PolarGrid, PolarAngleAxis, PolarRadiusAxis, Radar } from 'recharts';
import { TrendingUp, TrendingDown, Minus, AlertTriangle, Briefcase, DollarSign, Users, Building, Ghost, Zap } from 'lucide-react';

// Sample data - in production this would come from the Python backend API
const sampleHistoricalData = [
  { date: '2025-12-03', job_seeker_activity: 1250, layoff_fear: 890, hiring_optimism: 1100, ghost_frustration: 340, gen_z_sentiment: 520, exp_sentiment: 780 },
  { date: '2025-12-10', job_seeker_activity: 1320, layoff_fear: 920, hiring_optimism: 1050, ghost_frustration: 380, gen_z_sentiment: 545, exp_sentiment: 790 },
  { date: '2025-12-17', job_seeker_activity: 1410, layoff_fear: 980, hiring_optimism: 1020, ghost_frustration: 420, gen_z_sentiment: 590, exp_sentiment: 810 },
  { date: '2025-12-24', job_seeker_activity: 1280, layoff_fear: 850, hiring_optimism: 1080, ghost_frustration: 390, gen_z_sentiment: 510, exp_sentiment: 760 },
  { date: '2025-12-31', job_seeker_activity: 1520, layoff_fear: 1050, hiring_optimism: 980, ghost_frustration: 480, gen_z_sentiment: 620, exp_sentiment: 850 },
  { date: '2026-01-02', job_seeker_activity: 1680, layoff_fear: 1120, hiring_optimism: 920, ghost_frustration: 520, gen_z_sentiment: 670, exp_sentiment: 890 },
];

const sampleCategoryData = [
  { category: 'Business', added: 993, growth_7d: 2.3, growth_30d: 5.1, zscore: 1.8 },
  { category: 'Investing', added: 412, growth_7d: 3.1, growth_30d: 7.2, zscore: 2.4 },
  { category: 'Careers', added: 287, growth_7d: 4.2, growth_30d: 8.9, zscore: 2.8 },
  { category: 'Mental Health', added: 521, growth_7d: 1.8, growth_30d: 4.3, zscore: 1.2 },
  { category: 'News', added: 1205, growth_7d: -0.5, growth_30d: 1.2, zscore: -0.3 },
  { category: 'Self-Improvement', added: 634, growth_7d: 2.9, growth_30d: 6.1, zscore: 1.9 },
];

const sampleSignals = [
  { type: 'CATEGORY', name: 'Careers', severity: 'HIGH', zscore: 2.8, direction: 'UP', interpretation: 'Surge in career content - labor market anxiety, potential employment downturn ahead' },
  { type: 'KEYWORD', name: 'financial_fear', severity: 'HIGH', zscore: 2.4, direction: 'UP', interpretation: 'Fear-related financial keywords surging - protective positioning warranted' },
  { type: 'CATEGORY', name: 'Investing', severity: 'MEDIUM', zscore: 2.4, direction: 'UP', interpretation: 'Surge in investing content - potential retail investor FOMO' },
  { type: 'KEYWORD', name: 'employment_anxiety', severity: 'MEDIUM', zscore: 1.9, direction: 'UP', interpretation: 'Employment anxiety rising - potential leading indicator for economic slowdown' },
];

const radarData = [
  { metric: 'Job Search', value: 85, fullMark: 100 },
  { metric: 'Layoff Fear', value: 72, fullMark: 100 },
  { metric: 'Hiring Optimism', value: 45, fullMark: 100 },
  { metric: 'Remote Interest', value: 68, fullMark: 100 },
  { metric: 'Career Change', value: 78, fullMark: 100 },
  { metric: 'Ghost Job Talk', value: 62, fullMark: 100 },
];

const TrendIcon = ({ trend }) => {
  if (trend === 'UP') return <TrendingUp className="w-4 h-4 text-green-500" />;
  if (trend === 'DOWN') return <TrendingDown className="w-4 h-4 text-red-500" />;
  return <Minus className="w-4 h-4 text-gray-500" />;
};

const SeverityBadge = ({ severity }) => {
  const colors = {
    HIGH: 'bg-red-100 text-red-800 border-red-200',
    MEDIUM: 'bg-yellow-100 text-yellow-800 border-yellow-200',
    LOW: 'bg-green-100 text-green-800 border-green-200',
  };
  return (
    <span className={`px-2 py-1 rounded-full text-xs font-medium border ${colors[severity]}`}>
      {severity}
    </span>
  );
};

const MetricCard = ({ title, value, change, trend, icon: Icon, color }) => (
  <div className="bg-white rounded-xl shadow-sm border border-gray-100 p-4 hover:shadow-md transition-shadow">
    <div className="flex items-center justify-between mb-2">
      <span className="text-gray-500 text-sm font-medium">{title}</span>
      <Icon className={`w-5 h-5 ${color}`} />
    </div>
    <div className="flex items-end justify-between">
      <span className="text-2xl font-bold text-gray-900">{value.toLocaleString()}</span>
      <div className="flex items-center gap-1">
        <TrendIcon trend={trend} />
        <span className={`text-sm font-medium ${change >= 0 ? 'text-green-600' : 'text-red-600'}`}>
          {change >= 0 ? '+' : ''}{change}%
        </span>
      </div>
    </div>
  </div>
);

const InsightCard = ({ insight, platform }) => {
  const priorityColors = {
    HIGH: 'border-l-red-500 bg-red-50',
    MEDIUM: 'border-l-yellow-500 bg-yellow-50',
    LOW: 'border-l-green-500 bg-green-50',
  };
  
  return (
    <div className={`border-l-4 ${priorityColors[insight.priority]} p-4 rounded-r-lg`}>
      <div className="flex items-center justify-between mb-2">
        <span className="font-semibold text-gray-900">{insight.insight}</span>
        <SeverityBadge severity={insight.priority} />
      </div>
      <p className="text-sm text-gray-600 mb-2">
        <strong>Action:</strong> {insight.action}
      </p>
      <p className="text-xs text-gray-500">{insight.metric}</p>
    </div>
  );
};

// Map exported index field names → chart-friendly keys used throughout this file.
const INDEX_KEY_MAP = {
  job_seeker_activity_index: 'job_seeker_activity',
  layoff_fear_index:         'layoff_fear',
  hiring_optimism_index:     'hiring_optimism',
  remote_work_interest:      'remote_work',
  career_change_index:       'career_change',
  ghost_job_frustration:     'ghost_frustration',
  gen_z_job_sentiment:       'gen_z_sentiment',
  experienced_job_sentiment: 'exp_sentiment',
};

function normalizeHistorical(historical_indices) {
  // Sort ascending by date for charts, and rename fields.
  return [...historical_indices]
    .sort((a, b) => a.date.localeCompare(b.date))
    .map((row) => {
      const out = { date: row.date };
      for (const [src, dst] of Object.entries(INDEX_KEY_MAP)) {
        out[dst] = row[src] ?? 0;
      }
      return out;
    });
}

function pctChange(curr, prev) {
  if (!prev) return 0;
  return Math.round(((curr - prev) / prev) * 1000) / 10;
}

export default function PodcastTrendDashboard() {
  const [activeTab, setActiveTab] = useState('overview');
  const [timeRange, setTimeRange] = useState('7d');
  const [liveData, setLiveData] = useState(null);
  const [loadError, setLoadError] = useState(null);

  useEffect(() => {
    fetch('/job_market_dashboard.json', { cache: 'no-store' })
      .then((r) => {
        if (!r.ok) throw new Error(`HTTP ${r.status}`);
        return r.json();
      })
      .then((d) => setLiveData(d))
      .catch((e) => setLoadError(e.message));
  }, []);

  const historicalData = liveData
    ? normalizeHistorical(liveData.historical_indices)
    : sampleHistoricalData;
  const categoryData = sampleCategoryData;
  const signals = sampleSignals;

  const latest = historicalData[historicalData.length - 1] || {};
  const weekAgo = historicalData[Math.max(0, historicalData.length - 8)] || latest;
  const lastUpdatedLabel = liveData?.generated_at
    ? new Date(liveData.generated_at).toLocaleString()
    : new Date().toLocaleString();
  
  // Sample insights
  const rjrpInsights = [
    { priority: 'HIGH', insight: 'Ghost job frustration at 6-month high', action: 'Push "verified active jobs" messaging heavily', metric: 'Ghost job mentions +52% WoW' },
    { priority: 'MEDIUM', insight: 'Experienced professional search activity rising', action: 'Focus outreach on senior roles', metric: 'Experienced job content +18% WoW' },
  ];
  
  const gamedjobsInsights = [
    { priority: 'HIGH', insight: 'Gen Z job search activity surging', action: 'Launch new gamification challenge', metric: 'Gen Z content +28% WoW' },
    { priority: 'MEDIUM', insight: 'Side hustle content trending', action: 'Feature gig and flexible opportunities', metric: 'Side hustle mentions +35% WoW' },
  ];

  return (
    <div className="min-h-screen bg-gray-50">
      {/* Header */}
      <header className="bg-white border-b border-gray-200 sticky top-0 z-10">
        <div className="max-w-7xl mx-auto px-4 py-4">
          <div className="flex items-center justify-between">
            <div>
              <h1 className="text-2xl font-bold text-gray-900">Podcast Trend Intelligence</h1>
              <p className="text-sm text-gray-500">Alternative data for trading & job market signals</p>
            </div>
            <div className="flex items-center gap-4">
              <select 
                value={timeRange}
                onChange={(e) => setTimeRange(e.target.value)}
                className="px-3 py-2 border border-gray-300 rounded-lg text-sm"
              >
                <option value="7d">Last 7 Days</option>
                <option value="30d">Last 30 Days</option>
                <option value="90d">Last 90 Days</option>
              </select>
              <span className="text-sm text-gray-500">
                Last updated: {lastUpdatedLabel}
                {loadError && <span className="ml-2 text-red-500">(live data unavailable: {loadError})</span>}
              </span>
            </div>
          </div>
          
          {/* Tabs */}
          <div className="flex gap-1 mt-4">
            {['overview', 'trading', 'rjrp', 'gamedjobs'].map((tab) => (
              <button
                key={tab}
                onClick={() => setActiveTab(tab)}
                className={`px-4 py-2 rounded-t-lg font-medium text-sm transition-colors ${
                  activeTab === tab
                    ? 'bg-blue-600 text-white'
                    : 'bg-gray-100 text-gray-600 hover:bg-gray-200'
                }`}
              >
                {tab === 'overview' && '📊 Overview'}
                {tab === 'trading' && '💹 Trading Signals'}
                {tab === 'rjrp' && '🎯 RJRP Insights'}
                {tab === 'gamedjobs' && '🎮 GamedJobs Insights'}
              </button>
            ))}
          </div>
        </div>
      </header>

      <main className="max-w-7xl mx-auto px-4 py-6">
        {/* Overview Tab */}
        {activeTab === 'overview' && (
          <div className="space-y-6">
            {/* Key Metrics Grid */}
            <div className="grid grid-cols-2 md:grid-cols-4 lg:grid-cols-6 gap-4">
              {[
                { key: 'job_seeker_activity', title: 'Job Seeker Activity', icon: Briefcase, color: 'text-blue-500' },
                { key: 'layoff_fear',         title: 'Layoff Fear Index',  icon: AlertTriangle, color: 'text-red-500' },
                { key: 'hiring_optimism',     title: 'Hiring Optimism',    icon: Users, color: 'text-green-500' },
                { key: 'ghost_frustration',   title: 'Ghost Job Talk',     icon: Ghost, color: 'text-orange-500' },
                { key: 'gen_z_sentiment',     title: 'Gen Z Sentiment',    icon: Zap, color: 'text-purple-500' },
                { key: 'exp_sentiment',       title: 'Exp. Professional',  icon: Building, color: 'text-cyan-500' },
              ].map(({ key, title, icon, color }) => {
                const curr = latest[key] ?? 0;
                const prev = weekAgo[key] ?? 0;
                const change = pctChange(curr, prev);
                const trend = change > 0 ? 'UP' : change < 0 ? 'DOWN' : 'FLAT';
                return (
                  <MetricCard key={key} title={title} value={curr} change={change} trend={trend} icon={icon} color={color} />
                );
              })}
            </div>

            {/* Charts Row */}
            <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
              {/* Historical Trend Chart */}
              <div className="bg-white rounded-xl shadow-sm border border-gray-100 p-6">
                <h3 className="text-lg font-semibold text-gray-900 mb-4">Job Market Indices Trend</h3>
                <ResponsiveContainer width="100%" height={300}>
                  <LineChart data={historicalData}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#f0f0f0" />
                    <XAxis dataKey="date" tick={{ fontSize: 12 }} />
                    <YAxis tick={{ fontSize: 12 }} />
                    <Tooltip />
                    <Legend />
                    <Line type="monotone" dataKey="job_seeker_activity" stroke="#3B82F6" strokeWidth={2} name="Job Seeker Activity" />
                    <Line type="monotone" dataKey="layoff_fear" stroke="#EF4444" strokeWidth={2} name="Layoff Fear" />
                    <Line type="monotone" dataKey="hiring_optimism" stroke="#10B981" strokeWidth={2} name="Hiring Optimism" />
                  </LineChart>
                </ResponsiveContainer>
              </div>

              {/* Radar Chart */}
              <div className="bg-white rounded-xl shadow-sm border border-gray-100 p-6">
                <h3 className="text-lg font-semibold text-gray-900 mb-4">Current Market Sentiment Profile</h3>
                <ResponsiveContainer width="100%" height={300}>
                  <RadarChart data={radarData}>
                    <PolarGrid />
                    <PolarAngleAxis dataKey="metric" tick={{ fontSize: 11 }} />
                    <PolarRadiusAxis angle={30} domain={[0, 100]} />
                    <Radar name="Current" dataKey="value" stroke="#3B82F6" fill="#3B82F6" fillOpacity={0.5} />
                  </RadarChart>
                </ResponsiveContainer>
              </div>
            </div>

            {/* Category Performance */}
            <div className="bg-white rounded-xl shadow-sm border border-gray-100 p-6">
              <h3 className="text-lg font-semibold text-gray-900 mb-4">Podcast Category Performance</h3>
              <ResponsiveContainer width="100%" height={250}>
                <BarChart data={categoryData}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#f0f0f0" />
                  <XAxis dataKey="category" tick={{ fontSize: 12 }} />
                  <YAxis tick={{ fontSize: 12 }} />
                  <Tooltip />
                  <Bar dataKey="added" fill="#3B82F6" name="New Podcasts Added" radius={[4, 4, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          </div>
        )}

        {/* Trading Signals Tab */}
        {activeTab === 'trading' && (
          <div className="space-y-6">
            {/* Market Implications */}
            <div className="bg-gradient-to-r from-blue-600 to-blue-700 rounded-xl p-6 text-white">
              <h3 className="text-lg font-semibold mb-2">Market Implications</h3>
              <div className="grid grid-cols-3 gap-4">
                <div>
                  <span className="text-blue-200 text-sm">Overall Sentiment</span>
                  <p className="text-2xl font-bold">FEARFUL</p>
                </div>
                <div>
                  <span className="text-blue-200 text-sm">Risk Level</span>
                  <p className="text-2xl font-bold">ELEVATED</p>
                </div>
                <div>
                  <span className="text-blue-200 text-sm">Sectors to Watch</span>
                  <p className="text-sm mt-1">Consumer Discretionary (headwind), Healthcare/Wellness (tailwind)</p>
                </div>
              </div>
            </div>

            {/* Active Signals */}
            <div className="bg-white rounded-xl shadow-sm border border-gray-100 p-6">
              <h3 className="text-lg font-semibold text-gray-900 mb-4">Active Signals</h3>
              <div className="space-y-4">
                {signals.map((signal, idx) => (
                  <div key={idx} className="flex items-start gap-4 p-4 bg-gray-50 rounded-lg">
                    <div className="flex-shrink-0">
                      <SeverityBadge severity={signal.severity} />
                    </div>
                    <div className="flex-grow">
                      <div className="flex items-center gap-2 mb-1">
                        <span className="font-medium text-gray-900">{signal.name}</span>
                        <span className="text-xs text-gray-500 bg-gray-200 px-2 py-0.5 rounded">{signal.type}</span>
                        <TrendIcon trend={signal.direction} />
                      </div>
                      <p className="text-sm text-gray-600">{signal.interpretation}</p>
                    </div>
                    <div className="flex-shrink-0 text-right">
                      <span className="text-lg font-bold text-gray-900">Z: {signal.zscore}</span>
                    </div>
                  </div>
                ))}
              </div>
            </div>

            {/* Fear/Greed Comparison */}
            <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
              <div className="bg-white rounded-xl shadow-sm border border-gray-100 p-6">
                <h3 className="text-lg font-semibold text-gray-900 mb-4">Fear vs Greed Trend</h3>
                <ResponsiveContainer width="100%" height={250}>
                  <LineChart data={historicalData}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#f0f0f0" />
                    <XAxis dataKey="date" tick={{ fontSize: 12 }} />
                    <YAxis tick={{ fontSize: 12 }} />
                    <Tooltip />
                    <Legend />
                    <Line type="monotone" dataKey="layoff_fear" stroke="#EF4444" strokeWidth={2} name="Fear Index" />
                    <Line type="monotone" dataKey="hiring_optimism" stroke="#10B981" strokeWidth={2} name="Optimism Index" />
                  </LineChart>
                </ResponsiveContainer>
              </div>
              <div className="bg-white rounded-xl shadow-sm border border-gray-100 p-6">
                <h3 className="text-lg font-semibold text-gray-900 mb-4">Trading Notes</h3>
                <div className="space-y-3">
                  <div className="p-3 bg-red-50 border-l-4 border-red-500 rounded-r">
                    <p className="text-sm text-red-800"><strong>⚠️ Contrarian Signal:</strong> Retail investing content surging (+24% z-score). Historically precedes market corrections.</p>
                  </div>
                  <div className="p-3 bg-yellow-50 border-l-4 border-yellow-500 rounded-r">
                    <p className="text-sm text-yellow-800"><strong>📊 Sector Rotation:</strong> Mental health content up 18% - healthcare/wellness names may outperform.</p>
                  </div>
                  <div className="p-3 bg-blue-50 border-l-4 border-blue-500 rounded-r">
                    <p className="text-sm text-blue-800"><strong>🔍 Watch:</strong> Career anxiety at 6-month high. Consumer sentiment weakness likely.</p>
                  </div>
                </div>
              </div>
            </div>
          </div>
        )}

        {/* RJRP Tab */}
        {activeTab === 'rjrp' && (
          <div className="space-y-6">
            <div className="bg-gradient-to-r from-orange-500 to-red-500 rounded-xl p-6 text-white">
              <h3 className="text-xl font-bold mb-2">🎯 RJRP Intelligence Dashboard</h3>
              <p className="text-orange-100">Eliminating ghost jobs for experienced professionals</p>
            </div>

            {/* Key Metrics for RJRP */}
            <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
              <MetricCard title="Ghost Job Frustration" value={520} change={8.3} trend="UP" icon={Ghost} color="text-orange-500" />
              <MetricCard title="Exp. Professional Activity" value={890} change={4.7} trend="UP" icon={Building} color="text-blue-500" />
              <MetricCard title="Job Search Mentions" value={1680} change={10.5} trend="UP" icon={Briefcase} color="text-green-500" />
              <MetricCard title="Application Frustration" value={340} change={12.1} trend="UP" icon={AlertTriangle} color="text-red-500" />
            </div>

            {/* Ghost Job Trend */}
            <div className="bg-white rounded-xl shadow-sm border border-gray-100 p-6">
              <h3 className="text-lg font-semibold text-gray-900 mb-4">Ghost Job Frustration Trend</h3>
              <ResponsiveContainer width="100%" height={250}>
                <LineChart data={historicalData}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#f0f0f0" />
                  <XAxis dataKey="date" tick={{ fontSize: 12 }} />
                  <YAxis tick={{ fontSize: 12 }} />
                  <Tooltip />
                  <Line type="monotone" dataKey="ghost_frustration" stroke="#F97316" strokeWidth={3} name="Ghost Job Talk" dot={{ fill: '#F97316' }} />
                  <Line type="monotone" dataKey="exp_sentiment" stroke="#0EA5E9" strokeWidth={2} name="Exp. Professional Activity" />
                </LineChart>
              </ResponsiveContainer>
            </div>

            {/* Actionable Insights */}
            <div className="bg-white rounded-xl shadow-sm border border-gray-100 p-6">
              <h3 className="text-lg font-semibold text-gray-900 mb-4">Actionable Insights</h3>
              <div className="space-y-4">
                {rjrpInsights.map((insight, idx) => (
                  <InsightCard key={idx} insight={insight} platform="rjrp" />
                ))}
              </div>
            </div>

            {/* Content Ideas */}
            <div className="bg-white rounded-xl shadow-sm border border-gray-100 p-6">
              <h3 className="text-lg font-semibold text-gray-900 mb-4">Content & Marketing Ideas Based on Trends</h3>
              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                <div className="p-4 bg-orange-50 rounded-lg">
                  <h4 className="font-medium text-orange-800 mb-2">📝 Blog Topics</h4>
                  <ul className="text-sm text-orange-700 space-y-1">
                    <li>• "How to Spot a Ghost Job in 30 Seconds"</li>
                    <li>• "Why Your Applications Disappear (And What to Do)"</li>
                    <li>• "The Hidden Cost of Ghost Jobs for Senior Professionals"</li>
                  </ul>
                </div>
                <div className="p-4 bg-blue-50 rounded-lg">
                  <h4 className="font-medium text-blue-800 mb-2">📣 Ad Messaging</h4>
                  <ul className="text-sm text-blue-700 space-y-1">
                    <li>• "100% Verified Active Jobs - No Ghosts"</li>
                    <li>• "Stop Applying to Jobs That Don't Exist"</li>
                    <li>• "Your Experience Deserves Real Opportunities"</li>
                  </ul>
                </div>
              </div>
            </div>
          </div>
        )}

        {/* GamedJobs Tab */}
        {activeTab === 'gamedjobs' && (
          <div className="space-y-6">
            <div className="bg-gradient-to-r from-purple-500 to-pink-500 rounded-xl p-6 text-white">
              <h3 className="text-xl font-bold mb-2">🎮 GamedJobs Intelligence Dashboard</h3>
              <p className="text-purple-100">Gamified job search for Gen Z professionals</p>
            </div>

            {/* Key Metrics for GamedJobs */}
            <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
              <MetricCard title="Gen Z Job Sentiment" value={670} change={8.1} trend="UP" icon={Zap} color="text-purple-500" />
              <MetricCard title="Side Hustle Interest" value={450} change={12.3} trend="UP" icon={DollarSign} color="text-green-500" />
              <MetricCard title="Career Change Talk" value={380} change={6.2} trend="UP" icon={TrendingUp} color="text-blue-500" />
              <MetricCard title="Entry Level Activity" value={520} change={9.8} trend="UP" icon={Users} color="text-cyan-500" />
            </div>

            {/* Gen Z Trends */}
            <div className="bg-white rounded-xl shadow-sm border border-gray-100 p-6">
              <h3 className="text-lg font-semibold text-gray-900 mb-4">Gen Z Employment Trends</h3>
              <ResponsiveContainer width="100%" height={250}>
                <LineChart data={historicalData}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#f0f0f0" />
                  <XAxis dataKey="date" tick={{ fontSize: 12 }} />
                  <YAxis tick={{ fontSize: 12 }} />
                  <Tooltip />
                  <Legend />
                  <Line type="monotone" dataKey="gen_z_sentiment" stroke="#8B5CF6" strokeWidth={3} name="Gen Z Sentiment" dot={{ fill: '#8B5CF6' }} />
                  <Line type="monotone" dataKey="job_seeker_activity" stroke="#EC4899" strokeWidth={2} name="Overall Job Search" />
                </LineChart>
              </ResponsiveContainer>
            </div>

            {/* Actionable Insights */}
            <div className="bg-white rounded-xl shadow-sm border border-gray-100 p-6">
              <h3 className="text-lg font-semibold text-gray-900 mb-4">Actionable Insights</h3>
              <div className="space-y-4">
                {gamedjobsInsights.map((insight, idx) => (
                  <InsightCard key={idx} insight={insight} platform="gamedjobs" />
                ))}
              </div>
            </div>

            {/* Gamification Ideas */}
            <div className="bg-white rounded-xl shadow-sm border border-gray-100 p-6">
              <h3 className="text-lg font-semibold text-gray-900 mb-4">Gamification Opportunities Based on Trends</h3>
              <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
                <div className="p-4 bg-purple-50 rounded-lg">
                  <h4 className="font-medium text-purple-800 mb-2">🏆 New Challenge Ideas</h4>
                  <ul className="text-sm text-purple-700 space-y-1">
                    <li>• "Side Hustle Sprint" - 7-day gig challenge</li>
                    <li>• "Career Pivot Quest" - skill-building journey</li>
                    <li>• "First Job Finder" - entry-level achievement track</li>
                  </ul>
                </div>
                <div className="p-4 bg-pink-50 rounded-lg">
                  <h4 className="font-medium text-pink-800 mb-2">🎯 Featured Categories</h4>
                  <ul className="text-sm text-pink-700 space-y-1">
                    <li>• Remote-First Opportunities (+68% interest)</li>
                    <li>• Flexible/Gig Work (+35% interest)</li>
                    <li>• No Experience Required (+28% interest)</li>
                  </ul>
                </div>
                <div className="p-4 bg-cyan-50 rounded-lg">
                  <h4 className="font-medium text-cyan-800 mb-2">📱 Social Features</h4>
                  <ul className="text-sm text-cyan-700 space-y-1">
                    <li>• Leaderboards by industry</li>
                    <li>• "Career Story" sharing</li>
                    <li>• Peer mentorship matching</li>
                  </ul>
                </div>
              </div>
            </div>
          </div>
        )}
      </main>

      {/* Footer */}
      <footer className="bg-white border-t border-gray-200 mt-8">
        <div className="max-w-7xl mx-auto px-4 py-4">
          <p className="text-sm text-gray-500 text-center">
            Podcast Trend Intelligence • Data from Podcast Industry Insights & Listen Notes APIs • Updated daily
          </p>
        </div>
      </footer>
    </div>
  );
}
