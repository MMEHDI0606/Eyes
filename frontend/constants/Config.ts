export const Config = {
    API_BASE_URL: (process.env.EXPO_PUBLIC_API_URL ?? 'http://localhost:8000').replace(/\/+$/, ''),
};
