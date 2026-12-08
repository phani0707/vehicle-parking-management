import React from 'react';
import ReactDOM from 'react-dom/client';
import App from './App';
import { initFrontendTracing } from './observability/tracing';

initFrontendTracing();

ReactDOM.createRoot(document.getElementById('root')).render(
  <React.StrictMode>
    <App />
  </React.StrictMode>
);
