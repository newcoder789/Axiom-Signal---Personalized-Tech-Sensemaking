import { defineConfig } from "vitest/config";
import path from "path";

export default defineConfig({
    test: {
        environment: "node",
        globals: true,
        // Alias @/ to src/ so imports inside routes resolve correctly
        alias: {
            "@": path.resolve(__dirname, "./src"),
        },
    },
    resolve: {
        alias: {
            "@": path.resolve(__dirname, "./src"),
        },
    },
});
