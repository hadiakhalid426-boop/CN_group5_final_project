import vue from "@vitejs/plugin-vue";
export default {
  plugins: [vue()],
  server: { strictPort: true, proxy: { "/api": "http://127.0.0.1:8000" } },
};
