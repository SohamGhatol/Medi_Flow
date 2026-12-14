import React, { Suspense } from 'react';
import { BrowserRouter as Router, Routes, Route } from 'react-router-dom';

// Staff Portal Components
import LoginForm from './components/LoginForm';
import Dashboard from './components/Dashboard';
import MedicineTable from './components/MedicineTable';
import AddMedicine from './components/AddMedicine';
import EditMedicine from './components/EditMedicine';
import SalesForm from './components/SalesForm';
import SalesHistory from './components/SalesHistory';
import AdminPanel from './components/AdminPanel';
import SmartReplenishment from './components/SmartReplenishment';
import DeadStockAnalytics from './components/DeadStockAnalytics';
import OnlineOrders from './components/OnlineOrders';

// Customer Portal Components
import DualLoginPage from './components/DualLoginPage';
import CustomerLogin from './components/CustomerLogin';
import CustomerRegister from './components/CustomerRegister';
import ProductCatalog from './components/ProductCatalog';
import ShoppingCart from './components/ShoppingCart';
import Checkout from './components/Checkout';
import ProductDetails from './components/ProductDetails';
import OrderConfirmation from './components/OrderConfirmation';
import CustomerDashboard from './components/CustomerDashboard';
import OrderDetails from './components/OrderDetails';
import OrderTracking from './components/OrderTracking';
import CustomerProfile from './components/CustomerProfile';
import NotFound from './components/common/NotFound';

// Shared
import ChatWidgetV2 from './components/ChatWidgetV2';
import { AuthProvider } from './context/AuthContext';
import { AlertProvider } from './context/AlertContext';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { StaffRoute, CustomerRoute } from './components/common/ProtectedRoute';
import LoadingState from './components/common/LoadingState';

// Lazy-loaded heavy staff pages
const Reports = React.lazy(() => import('./components/Reports'));
const ExpiryDashboard = React.lazy(() => import('./components/ExpiryDashboard'));
const DemandAnalytics = React.lazy(() => import('./components/DemandAnalytics'));

const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      refetchOnWindowFocus: false,
      retry: 1,
      staleTime: 30000,
    },
  },
});

function App() {
  return (
    <QueryClientProvider client={queryClient}>
      <AlertProvider>
        <AuthProvider>
          <Router>
            <div className="App">
              <Suspense fallback={<LoadingState fullScreen message="Loading page..." />}>
                <Routes>
                  {/* Landing Page */}
                  <Route path="/" element={<DualLoginPage />} />

                  {/* Public Staff Auth */}
                  <Route path="/login" element={<LoginForm />} />

                  {/* Protected Staff Routes */}
                  <Route element={<StaffRoute />}>
                    <Route path="/dashboard" element={<Dashboard />} />
                    <Route path="/medicines" element={<MedicineTable />} />
                    <Route path="/medicines/add" element={<AddMedicine />} />
                    <Route path="/medicines/edit/:id" element={<EditMedicine />} />
                    <Route path="/sales" element={<SalesForm />} />
                    <Route path="/sales/history" element={<SalesHistory />} />
                    <Route path="/reports" element={<Reports />} />
                    <Route path="/expiry-intelligence" element={<ExpiryDashboard />} />
                    <Route path="/smart-replenishment" element={<SmartReplenishment />} />
                    <Route path="/demand-analytics" element={<DemandAnalytics />} />
                    <Route path="/dead-stock" element={<DeadStockAnalytics />} />
                    <Route path="/online-orders" element={<OnlineOrders />} />
                  </Route>

                  {/* Admin-only Staff Routes */}
                  <Route element={<StaffRoute roles={['Admin']} />}>
                    <Route path="/admin" element={<AdminPanel />} />
                  </Route>

                  {/* Public Customer Routes */}
                  <Route path="/customer/login" element={<CustomerLogin />} />
                  <Route path="/customer/register" element={<CustomerRegister />} />
                  <Route path="/shop" element={<ProductCatalog />} />
                  <Route path="/product/:id" element={<ProductDetails />} />

                    {/* Protected Customer Routes */}
                  <Route element={<CustomerRoute />}>
                    <Route path="/customer/profile" element={<CustomerProfile />} />
                    <Route path="/cart" element={<ShoppingCart />} />
                    <Route path="/checkout" element={<Checkout />} />
                    <Route path="/order-confirmation" element={<OrderConfirmation />} />
                    <Route path="/customer/orders" element={<CustomerDashboard />} />
                    <Route path="/customer/orders/:orderId" element={<OrderDetails />} />
                    <Route path="/customer/orders/:orderId/track" element={<OrderTracking />} />
                  </Route>

                  {/* 404 Catch-All Route */}
                  <Route path="*" element={<NotFound />} />
                </Routes>
              </Suspense>
              <ChatWidgetV2 />
            </div>
          </Router>
        </AuthProvider>
      </AlertProvider>
    </QueryClientProvider>
  );
}

export default App;