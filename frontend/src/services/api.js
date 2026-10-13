import { staffApi } from './clients';
import { staffOrderService } from './staffOrder.service';

export const onlineOrders = staffOrderService;
export const api = staffApi;

export default staffApi;