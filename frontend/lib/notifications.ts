import { api } from './api';

export interface Notification {
  id: number;
  user?: number;
  notification_type: string;
  priority: string;
  title: string;
  message: string;
  related_object_type?: string;
  related_object_id?: number;
  is_read: boolean;
  read_at?: string;
  created_at: string;
}

export const notificationService = {
  async getAll(): Promise<Notification[]> {
    const response = await api.get('/notifications/notifications/');
    return response.data.results || response.data;
  },

  async getUnreadCount(): Promise<number> {
    const response = await api.get('/notifications/notifications/unread_count/');
    return response.data.count || 0;
  },

  async markAsRead(id: number): Promise<void> {
    await api.post(`/notifications/notifications/${id}/mark_read/`);
  },

  async markAllAsRead(): Promise<void> {
    await api.post('/notifications/notifications/mark_all_read/');
  },
};

