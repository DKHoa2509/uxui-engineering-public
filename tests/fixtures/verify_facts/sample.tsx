// Golden sample of the JSX/TSX Source adapter (Story 6.3): every construct it reads or counts.
import styled, { css } from 'styled-components';

const box = { color: '#ff0000' };

export const Card = ({ cls, theme, c, ...props }: Props) => (
  <section className="p-4 text-[11px]" style={{ color: '#123456', padding: 13, zIndex: 2, '--gap': 4 }}>
    <h2 class="font-bold">Título</h2>
    <div className={`m-2 ${cls}`} />
    <div className={cls} style={box} />
    <div className={'a ' + cls} {...props} />
    <div style={{ color: theme.danger, marginTop: -4, WebkitTransition: 'none' }} />
    <svg><path fill="#f00" stroke={c} /></svg>
    <Icon iconClassName="bg-[#123456]" classNames={{ root: 'x' }} />
    <p style="color: red; margin: 3px">x</p>
  </section>
);

export const Box = styled.div`
  color: ${(p) => p.c};
  background: #fff;
  &:hover { padding: 4px; }
`;
export const Accent = css`--accent: #0a0;`;
export const Obj = css({ fontSize: 12 });
export type * from './types';
