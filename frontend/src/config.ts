// Central API config — swap VITE_API_BASE_URL env var to point to Render in production
export const API_BASE = import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000';
