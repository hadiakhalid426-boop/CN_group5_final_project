import vue from "@vitejs/plugin-vue";
export default {
  plugins: [vue()],
  server: {
    strictPort: true,
    proxy: {
      "/ws": { target: "ws://127.0.0.1:8000", ws: true, changeOrigin: false },
      "/api": "http://127.0.0.1:8000",
    },
  },
};
