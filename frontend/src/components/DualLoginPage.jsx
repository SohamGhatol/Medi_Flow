import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';

const DualLoginPage = () => {
  const navigate = useNavigate();

  return (
    <div className="min-h-screen flex flex-col justify-center items-center bg-slate-50 py-4 sm:py-6 px-4 sm:px-6">
      <div className="max-w-4xl w-full my-auto">
        {/* Logo and Title */}
        <div className="text-center mb-4 sm:mb-6 animate-fade-in">
          <div className="mx-auto mb-2">
            <img 
              src="/logo.png" 
              alt="Medi-Flow Systems Logo" 
              className="h-14 sm:h-16 w-auto mx-auto object-contain"
              onError={(e) => {
                e.target.style.display = 'none';
              }}
            />
          </div>
          <h1 className="text-2xl sm:text-3xl font-bold text-primary-900 tracking-tight">
            Welcome to Medi-Flow Systems
          </h1>
          <p className="text-xs sm:text-sm text-primary-700 mt-0.5">
            Smart Management. Better Health.
          </p>
        </div>

        {/* Dual Login Cards */}
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4 sm:gap-6">
          {/* Customer Login Card */}
          <div className="bg-white rounded-2xl shadow-lg hover:shadow-xl border border-gray-100 p-5 sm:p-6 transition duration-200 flex flex-col justify-between animate-slide-up">
            <div>
              <div className="text-center mb-4">
                <div className="mx-auto h-12 w-12 sm:h-14 sm:w-14 bg-accent-100 text-accent-600 rounded-full flex items-center justify-center mb-2.5 shadow-sm">
                  <svg className="h-6 w-6 sm:h-7 sm:w-7" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M16 11V7a4 4 0 00-8 0v4M5 9h14l1 12H4L5 9z" />
                  </svg>
                </div>
                <h2 className="text-xl sm:text-2xl font-bold text-gray-900">
                  Customer Portal
                </h2>
                <p className="text-xs sm:text-sm text-gray-500 mt-0.5">
                  Shop medicines & track prescriptions online
                </p>
              </div>

              <div className="space-y-2.5">
                <button
                  onClick={() => navigate('/customer/login')}
                  className="w-full flex justify-center py-2.5 px-4 border border-transparent rounded-lg shadow-sm text-sm sm:text-base font-semibold text-white bg-accent-600 hover:bg-accent-700 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-accent-500 transition duration-150"
                >
                  Customer Login
                </button>
                
                <button
                  onClick={() => navigate('/customer/register')}
                  className="w-full flex justify-center py-2 px-4 border-2 border-accent-500 rounded-lg text-sm sm:text-base font-semibold text-accent-700 bg-white hover:bg-accent-50 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-accent-500 transition duration-150"
                >
                  Create Account
                </button>
              </div>
            </div>

            <div className="mt-4 pt-3.5 border-t border-gray-100">
              <p className="text-xs font-semibold text-gray-500 uppercase tracking-wider mb-2">
                Customer features:
              </p>
              <ul className="text-xs sm:text-sm text-gray-600 space-y-1.5">
                <li className="flex items-center">
                  <svg className="h-4 w-4 text-accent-500 mr-2 flex-shrink-0" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2.5} d="M5 13l4 4L19 7" />
                  </svg>
                  <span>Browse catalog with live stock search</span>
                </li>
                <li className="flex items-center">
                  <svg className="h-4 w-4 text-accent-500 mr-2 flex-shrink-0" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2.5} d="M5 13l4 4L19 7" />
                  </svg>
                  <span>Upload & review prescriptions</span>
                </li>
                <li className="flex items-center">
                  <svg className="h-4 w-4 text-accent-500 mr-2 flex-shrink-0" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2.5} d="M5 13l4 4L19 7" />
                  </svg>
                  <span>Real-time order timeline & tracking</span>
                </li>
              </ul>
            </div>
          </div>

          {/* Staff Login Card */}
          <div className="bg-white rounded-2xl shadow-lg hover:shadow-xl border border-gray-100 p-5 sm:p-6 transition duration-200 flex flex-col justify-between animate-slide-up" style={{ animationDelay: '0.1s' }}>
            <div>
              <div className="text-center mb-4">
                <div className="mx-auto h-12 w-12 sm:h-14 sm:w-14 bg-primary-100 text-primary-600 rounded-full flex items-center justify-center mb-2.5 shadow-sm">
                  <svg className="h-6 w-6 sm:h-7 sm:w-7" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M21 13.255A23.931 23.931 0 0112 15c-3.183 0-6.22-.62-9-1.745M16 6V4a2 2 0 00-2-2h-4a2 2 0 00-2 2v2m4 6h.01M5 20h14a2 2 0 002-2V8a2 2 0 00-2-2H5a2 2 0 00-2 2v10a2 2 0 002 2z" />
                  </svg>
                </div>
                <h2 className="text-xl sm:text-2xl font-bold text-gray-900">
                  Staff Portal
                </h2>
                <p className="text-xs sm:text-sm text-gray-500 mt-0.5">
                  Manage inventory, POS sales & pharmacy operations
                </p>
              </div>

              <div className="space-y-2.5">
                <button
                  onClick={() => navigate('/login')}
                  className="w-full flex justify-center py-2.5 px-4 border border-transparent rounded-lg shadow-sm text-sm sm:text-base font-semibold text-white bg-primary-600 hover:bg-primary-700 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-primary-500 transition duration-150"
                >
                  Staff Login
                </button>
                <div className="py-2 text-center text-xs text-gray-400">
                  Restricted to authorized pharmacy personnel
                </div>
              </div>
            </div>

            <div className="mt-4 pt-3.5 border-t border-gray-100">
              <p className="text-xs font-semibold text-gray-500 uppercase tracking-wider mb-2">
                Staff portal includes:
              </p>
              <ul className="text-xs sm:text-sm text-gray-600 space-y-1.5">
                <li className="flex items-center">
                  <svg className="h-4 w-4 text-primary-500 mr-2 flex-shrink-0" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2.5} d="M5 13l4 4L19 7" />
                  </svg>
                  <span>Inventory management & FIFO batch control</span>
                </li>
                <li className="flex items-center">
                  <svg className="h-4 w-4 text-primary-500 mr-2 flex-shrink-0" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2.5} d="M5 13l4 4L19 7" />
                  </svg>
                  <span>Online orders & delivery OTP verification</span>
                </li>
                <li className="flex items-center">
                  <svg className="h-4 w-4 text-primary-500 mr-2 flex-shrink-0" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2.5} d="M5 13l4 4L19 7" />
                  </svg>
                  <span>Prescription AI verification & review desk</span>
                </li>
                <li className="flex items-center">
                  <svg className="h-4 w-4 text-primary-500 mr-2 flex-shrink-0" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2.5} d="M5 13l4 4L19 7" />
                  </svg>
                  <span>Sales billing & analytics reports</span>
                </li>
              </ul>
            </div>
          </div>
        </div>

        {/* Footer */}
        <div className="text-center mt-3 sm:mt-5 text-slate-400 text-xs">
          <p>© 2025 Medi-Flow Systems. All rights reserved.</p>
        </div>
      </div>
    </div>
  );
};

export default DualLoginPage;
