import api from './api';

export type DocumentStatus = 'draft' | 'waiting' | 'ready' | 'done' | 'canceled';

export interface Receipt {
  id: number;
  document_number: string;
  status: DocumentStatus;
  warehouse: number;
  warehouse_name?: string;
  supplier: string;
  supplier_reference?: string;
  created_by: number;
  created_by_name?: string;
  notes?: string;
  items?: ReceiptItem[];
  created_at: string;
  updated_at: string;
}

export interface ReceiptItem {
  id?: number;
  product: number;
  product_name?: string;
  product_sku?: string;
  quantity_ordered: number;
  quantity_received: number;
  unit_price?: number;
}

export interface DeliveryOrder {
  id: number;
  document_number: string;
  status: DocumentStatus;
  warehouse: number;
  warehouse_name?: string;
  customer: string;
  customer_reference?: string;
  shipping_address?: string;
  created_by: number;
  created_by_name?: string;
  notes?: string;
  items?: DeliveryItem[];
  created_at: string;
  updated_at: string;
}

export interface DeliveryItem {
  id?: number;
  product: number;
  product_name?: string;
  product_sku?: string;
  quantity: number;
}

export interface InternalTransfer {
  id: number;
  document_number: string;
  status: DocumentStatus;
  warehouse: number;
  warehouse_name?: string;
  to_warehouse: number;
  to_warehouse_name?: string;
  created_by: number;
  created_by_name?: string;
  notes?: string;
  items?: TransferItem[];
  created_at: string;
  updated_at: string;
}

export interface TransferItem {
  id?: number;
  product: number;
  product_name?: string;
  product_sku?: string;
  quantity: number;
}

export interface StockAdjustment {
  id: number;
  document_number: string;
  status: DocumentStatus;
  warehouse: number;
  warehouse_name?: string;
  reason: string;
  adjustment_type: 'increase' | 'decrease' | 'set';
  created_by: number;
  created_by_name?: string;
  notes?: string;
  items?: AdjustmentItem[];
  created_at: string;
  updated_at: string;
}

export interface AdjustmentItem {
  id?: number;
  product: number;
  product_name?: string;
  product_sku?: string;
  current_quantity: number;
  adjustment_quantity: number;
  reason?: string;
}

export const operationsService = {
  // Receipts
  async getReceipts(params?: {
    status?: DocumentStatus;
    warehouse?: number;
    search?: string;
    page?: number;
  }): Promise<{ results: Receipt[]; count: number }> {
    const response = await api.get('/operations/receipts/', { params });
    return response.data;
  },

  async getReceipt(id: number): Promise<Receipt> {
    const response = await api.get(`/operations/receipts/${id}/`);
    return response.data;
  },

  async createReceipt(data: Partial<Receipt>): Promise<Receipt> {
    const response = await api.post('/operations/receipts/', data);
    return response.data;
  },

  async validateReceipt(id: number): Promise<{ success: boolean; message: string }> {
    const response = await api.post(`/operations/receipts/${id}/validate/`);
    return response.data;
  },

  // Deliveries
  async getDeliveries(params?: {
    status?: DocumentStatus;
    warehouse?: number;
    search?: string;
    page?: number;
  }): Promise<{ results: DeliveryOrder[]; count: number }> {
    const response = await api.get('/operations/deliveries/', { params });
    return response.data;
  },

  async getDelivery(id: number): Promise<DeliveryOrder> {
    const response = await api.get(`/operations/deliveries/${id}/`);
    return response.data;
  },

  async createDelivery(data: Partial<DeliveryOrder>): Promise<DeliveryOrder> {
    const response = await api.post('/operations/deliveries/', data);
    return response.data;
  },

  async validateDelivery(id: number): Promise<{ success: boolean; message: string }> {
    const response = await api.post(`/operations/deliveries/${id}/validate/`);
    return response.data;
  },

  // Transfers
  async getTransfers(params?: {
    status?: DocumentStatus;
    warehouse?: number;
    search?: string;
    page?: number;
  }): Promise<{ results: InternalTransfer[]; count: number }> {
    const response = await api.get('/operations/transfers/', { params });
    return response.data;
  },

  async getTransfer(id: number): Promise<InternalTransfer> {
    const response = await api.get(`/operations/transfers/${id}/`);
    return response.data;
  },

  async createTransfer(data: Partial<InternalTransfer>): Promise<InternalTransfer> {
    const response = await api.post('/operations/transfers/', data);
    return response.data;
  },

  async validateTransfer(id: number): Promise<{ success: boolean; message: string }> {
    const response = await api.post(`/operations/transfers/${id}/validate/`);
    return response.data;
  },

  // Adjustments
  async getAdjustments(params?: {
    status?: DocumentStatus;
    warehouse?: number;
    search?: string;
    page?: number;
  }): Promise<{ results: StockAdjustment[]; count: number }> {
    const response = await api.get('/operations/adjustments/', { params });
    return response.data;
  },

  async getAdjustment(id: number): Promise<StockAdjustment> {
    const response = await api.get(`/operations/adjustments/${id}/`);
    return response.data;
  },

  async createAdjustment(data: Partial<StockAdjustment>): Promise<StockAdjustment> {
    const response = await api.post('/operations/adjustments/', data);
    return response.data;
  },

  async validateAdjustment(id: number): Promise<{ success: boolean; message: string }> {
    const response = await api.post(`/operations/adjustments/${id}/validate/`);
    return response.data;
  },
};

