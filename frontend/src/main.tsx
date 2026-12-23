import { StrictMode } from 'react';
import { createRoot } from 'react-dom/client';
import { App } from './App';
import { applyThemeClass, useUiStore } from './store/uiStore';
import './index.css';

// Initialize theme before first paint
applyThemeClass(useUiStore.getState().theme);

createRoot(document.getElementById('root')!).render(
  <StrictMode>
    <App />
  </StrictMode>
);
