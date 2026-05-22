module.exports = {
  root: true,
  env: { browser: true, es2022: true, node: true },
  extends: ["eslint:recommended"],
  ignorePatterns: ["dist", ".eslintrc.cjs"],
  parser: undefined,
  plugins: ["react-refresh", "react-hooks"],
  rules: {
    "no-unused-vars": "off",
    "no-undef": "off",
  },
};
