/// <reference types="vite/client" />

// Allow importing CSS modules
declare module "*.module.css" {
  const classes: Record<string, string>;
  export default classes;
}
