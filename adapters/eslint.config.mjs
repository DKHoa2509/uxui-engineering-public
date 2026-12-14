// Optional plain-JS lint preset; not a JSX/TS/React/CSS-in-JS analyzer.
export default [{
  files: ['**/*.js','**/*.mjs'],
  languageOptions: { ecmaVersion: 'latest', sourceType:'module', globals: { document:'readonly', window:'readonly', console:'readonly', Intl:'readonly', setTimeout:'readonly' } },
  rules: { 'no-eval':'error', 'no-implied-eval':'error', 'no-undef':'error', 'no-unreachable':'error', 'no-unused-vars':['warn',{argsIgnorePattern:'^_'}] }
}];
