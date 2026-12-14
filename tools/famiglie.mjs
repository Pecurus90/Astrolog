// A property's family: shorthand and longhands that can override each other (CSS specs).

// longhands that share no prefix with their shorthand
const FAMILIES = {
  top: "inset",
  right: "inset",
  bottom: "inset",
  left: "inset",
  row: "gap",
  column: "gap",
  columns: "gap",
  place: "align",
  justify: "align",
  line: "font",
};

export const family = (prop) => {
  if (prop.startsWith("--")) return prop;
  const head = prop.replace(/^-(webkit|moz|ms)-/, "").split("-")[0];
  return FAMILIES[head] ?? head;
};
