'use client';

import { useState, useEffect } from 'react';
import Layout from '@/components/Layout';
import { analyticsService, AnalyticsDashboard } from '@/lib/analytics';
import { BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, Legend, PieChart, Pie, Cell } from 'recharts';
import { TrendingUp, Package, DollarSign, AlertTriangle } from 'lucide-react';

const COLORS = ['#3B82F6', '#10B981', '#F59E0B'];

export default function AnalyticsPage() {
  const [analytics, setAnalytics] = useState<AnalyticsDashboard | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    loadAnalytics();
  }, []);

  const loadAnalytics = async () => {
    try {
      setLoading(true);
      const data = await analyticsService.getAnalyticsDashboard();
      setAnalytics(data);
    } catch (error: any) {
      console.error('Error loading analytics:', error);
    } finally {
      setLoading(false);
    }
  };

  if (loading) {
    return (
      <Layout>
        <div className="text-center py-8 text-gray-500">Loading analytics...</div>
      </Layout>
    );
  }

  if (!analytics) {
    return (
      <Layout>
        <div className="text-center py-8 text-gray-500">No analytics data available</div>
      </Layout>
    );
  }

  const abcData = [
    {
      name: 'Class A',
      value: analytics.abc_analysis.class_a.value,
      count: analytics.abc_analysis.class_a.count,
      percentage: analytics.abc_analysis.class_a.percentage,
    },
    {
      name: 'Class B',
      value: analytics.abc_analysis.class_b.value,
      count: analytics.abc_analysis.class_b.count,
      percentage: analytics.abc_analysis.class_b.percentage,
    },
    {
      name: 'Class C',
      value: analytics.abc_analysis.class_c.value,
      count: analytics.abc_analysis.class_c.count,
      percentage: analytics.abc_analysis.class_c.percentage,
    },
  ];

  return (
    <Layout>
      <div className="space-y-6">
        <div>
          <h1 className="text-3xl font-bold text-gray-900">Analytics Dashboard</h1>
          <p className="text-gray-600 mt-1">Comprehensive inventory insights and metrics</p>
        </div>

        {/* KPI Cards */}
        <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
          <div className="bg-white rounded-lg shadow p-6 hover:shadow-xl hover:-translate-y-1 transition-all duration-300">
            <div className="flex items-center justify-between">
              <div>
                <p className="text-gray-600 text-sm">Total Inventory Value</p>
                <p className="text-2xl font-bold mt-2">
                  ${analytics.total_inventory_value.toLocaleString()}
                </p>
              </div>
              <DollarSign size={32} className="text-primary-600" />
            </div>
          </div>

          <div className="bg-white rounded-lg shadow p-6 hover:shadow-xl hover:-translate-y-1 transition-all duration-300">
            <div className="flex items-center justify-between">
              <div>
                <p className="text-gray-600 text-sm">Inventory Turnover</p>
                <p className="text-2xl font-bold mt-2">
                  {analytics.inventory_turnover.ratio.toFixed(2)}x
                </p>
              </div>
              <TrendingUp size={32} className="text-green-600" />
            </div>
          </div>

          <div className="bg-white rounded-lg shadow p-6 hover:shadow-xl hover:-translate-y-1 transition-all duration-300">
            <div className="flex items-center justify-between">
              <div>
                <p className="text-gray-600 text-sm">Dead Stock Products</p>
                <p className="text-2xl font-bold mt-2">{analytics.dead_stock.product_count}</p>
              </div>
              <AlertTriangle size={32} className="text-orange-600" />
            </div>
          </div>

          <div className="bg-white rounded-lg shadow p-6 hover:shadow-xl hover:-translate-y-1 transition-all duration-300">
            <div className="flex items-center justify-between">
              <div>
                <p className="text-gray-600 text-sm">Dead Stock Value</p>
                <p className="text-2xl font-bold mt-2">
                  ${analytics.dead_stock.total_value.toLocaleString()}
                </p>
              </div>
              <Package size={32} className="text-red-600" />
            </div>
          </div>
        </div>

        {/* ABC Analysis Chart */}
        <div className="bg-white rounded-lg shadow p-6">
          <h2 className="text-xl font-bold mb-4">ABC Analysis</h2>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
            <div>
              <BarChart width={400} height={300} data={abcData}>
                <CartesianGrid strokeDasharray="3 3" />
                <XAxis dataKey="name" />
                <YAxis />
                <Tooltip />
                <Legend />
                <Bar dataKey="value" fill="#3B82F6" />
              </BarChart>
            </div>
            <div>
              <PieChart width={400} height={300}>
                <Pie
                  data={abcData}
                  cx={200}
                  cy={150}
                  labelLine={false}
                  label={({ name, percentage }) => `${name}: ${percentage.toFixed(1)}%`}
                  outerRadius={80}
                  fill="#8884d8"
                  dataKey="value"
                >
                  {abcData.map((entry, index) => (
                    <Cell key={`cell-${index}`} fill={COLORS[index % COLORS.length]} />
                  ))}
                </Pie>
                <Tooltip />
              </PieChart>
            </div>
          </div>
          <div className="mt-4 grid grid-cols-3 gap-4">
            {abcData.map((item) => (
              <div key={item.name} className="text-center p-4 bg-gray-50 rounded-lg">
                <p className="font-semibold text-lg">{item.name}</p>
                <p className="text-2xl font-bold text-primary-600 mt-2">
                  ${item.value.toLocaleString()}
                </p>
                <p className="text-sm text-gray-600 mt-1">
                  {item.count} products ({item.percentage.toFixed(1)}%)
                </p>
              </div>
            ))}
          </div>
        </div>

        {/* Inventory Turnover Details */}
        <div className="bg-white rounded-lg shadow p-6">
          <h2 className="text-xl font-bold mb-4">Inventory Turnover Details</h2>
          <div className="grid grid-cols-3 gap-4">
            <div className="p-4 bg-blue-50 rounded-lg">
              <p className="text-sm text-gray-600">Turnover Ratio</p>
              <p className="text-2xl font-bold text-blue-600 mt-2">
                {analytics.inventory_turnover.ratio.toFixed(2)}x
              </p>
            </div>
            <div className="p-4 bg-green-50 rounded-lg">
              <p className="text-sm text-gray-600">COGS</p>
              <p className="text-2xl font-bold text-green-600 mt-2">
                ${analytics.inventory_turnover.cogs.toLocaleString()}
              </p>
            </div>
            <div className="p-4 bg-purple-50 rounded-lg">
              <p className="text-sm text-gray-600">Avg Inventory</p>
              <p className="text-2xl font-bold text-purple-600 mt-2">
                ${analytics.inventory_turnover.average_inventory.toLocaleString()}
              </p>
            </div>
          </div>
        </div>
      </div>
    </Layout>
  );
}

