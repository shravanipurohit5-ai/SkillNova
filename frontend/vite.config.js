import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'

// https://vite.dev/config/
export default defineConfig({
  plugins: [react()],
  server: {
    // Frontend runs separately from the FastAPI backend (port 8002).
    port: 5175,
    strictPort: true,
  },
})
