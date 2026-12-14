// The frontend's node modules for the sheet tools of tools/ (postcss and its selector parser).
import { createRequire } from "node:module";
import { pathToFileURL } from "node:url";

const require = createRequire(
  new URL("../frontend/package.json", import.meta.url),
);
export const load = async (name) =>
  import(pathToFileURL(require.resolve(name)).href);
export const postcss = (await load("postcss")).default;
export const parser = (await load("postcss-selector-parser")).default;
