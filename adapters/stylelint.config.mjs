// Optional additional adapter. Review/install pinned deps; not run in offline RC environment.
// The Python tinycss2 adapter provides the executed baseline and checks declared tokens.
export default {
  rules: {
    'color-no-hex': true,
    'declaration-property-value-disallowed-list': {
      '/.*/': ['/var\\(\\s*--ds-primitive-/','/\\b(?:rgb|rgba|hsl|hsla|oklch|oklab)\\(/'],
      '/^(padding|margin|gap|font-size|border-radius)/': ['/(?:^|[\\s,(])(?:[1-9]\\d*(?:\\.\\d+)?|0\\.\\d+)(?:px|rem|em)(?:$|[\\s,)])/']
    }
  }
};
