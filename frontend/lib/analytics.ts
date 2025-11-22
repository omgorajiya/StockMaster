import { api } from './api';

export interface ABCAnalysis {
  products: Array<{
    product_id: number;
    product_name: string;
    sku: string;
    category: string | null;
    stock_quantity: number;
    unit_price: number;
    total_value: number;
    classification: 'A' | 'B' | 'C';
  }>;
  summary: {
    total_products: number;
    total_value: number;
    class_a_count: number;
    class_b_count: number;
    class_c_count: number;
  };
}

export interface InventoryTurnover {
  turnover_ratio: number;
  cogs: number;
  average_inventory: number;
  period_months: number;
  start_date: string;
  end_date: string;
}

export interface AnalyticsDashboard {
  abc_analysis: {
    class_a: { count: number; value: number; percentage: number };
    class_b: { count: number; value: number; percentage: number };
    class_c: { count: number; value: number; percentage: number };
  };
  inventory_turnover: {
    ratio: number;
    cogs: number;
    average_inventory: number;
  };
  dead_stock: {
    product_count: number;
    total_value: number;
  };
  total_inventory_value: number;
}

export const analyticsService = {
  async getABCAnalysis(): Promise<ABCAnalysis> {
    const response = await api.get('/dashboard/abc-analysis/');
    return response.data;
  },

  async getInventoryTurnover(months: number = 12): Promise<InventoryTurnover> {
    const response = await api.get(`/dashboard/inventory-turnover/?months=${months}`);
    return response.data;
  },

  async getAnalyticsDashboard(): Promise<AnalyticsDashboard> {
    const response = await api.get('/dashboard/analytics/');
    return response.data;
  },
};

