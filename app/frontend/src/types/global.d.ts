// Global type declarations to resolve module import errors
declare module 'react';
declare module 'swr';
declare module 'recharts';
declare module 'date-fns';

// Additional type declarations for libraries
interface Window {
  __REDUX_DEVTOOLS_EXTENSION_COMPOSE__?: any;
}

declare namespace JSX {
  interface IntrinsicElements {
    [elemName: string]: any;
  }
}

export {};