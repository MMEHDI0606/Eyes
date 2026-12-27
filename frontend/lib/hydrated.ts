import { useSyncExternalStore } from 'react';

const never = () => () => {};

/** False while rendering the exported HTML and while hydrating it, then true. */
export const useHydrated = () => useSyncExternalStore(never, () => true, () => false);
