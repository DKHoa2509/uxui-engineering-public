"""Plan alpha.13, 2a, 2b, 2d, 2f: what the JSX/TSX adapter reads of class values held in the file, and class keys."""
from __future__ import annotations

import time

import pytest

from uxui_cli.verify import jsx_facts

LIMIT_SECONDS = 10.0  # each takes well under a second; without the caps, minutes
# (code, classes read, expressions not read)
CASES: list[tuple[str, list[str], int]] = [
    ('const B="a b"; const X=()=><p className={B}/>;', ['a', 'b'], 0),
    ('const B="a"; const X=()=><p className={`${B} c ${on?"x":"y"}`}/>;', ['a', 'c', 'x', 'y'], 0),
    ('const B="a"; const X=()=><p className={`t-${B}`}/>;', [], 1),
    ('let B="a"; B="b"; const X=()=><p className={B}/>;', [], 1),
    ('const B="a"; const X=()=><p className={B}/>; function f(B){}', [], 1),
    ('const T={a:"x",b:"y"}; const X=()=><p className={T[k]}/>;', ['x', 'y'], 0),
    ('const T={a:"x",b:"y"} as const; const X=()=><p className={cn("z",T.a, on && T["b"])}/>;', ['x', 'y', 'z'], 0),
    ('const T={a:"x"}; T.bad="y"; const X=()=><p className={T[k]}/>;', [], 1),
    ('const T={list:["x"]}; T.list.push("y"); const X=()=><p className={clsx(T.list)}/>;', [], 1),
    ('const T=["x"]; (T as string[]).push("y"); const X=()=><p className={clsx(T)}/>;', [], 1),
    ('const T=["x"]; const X=()=><p className={clsx(T)}/>;', ['x'], 0),
    ('const T={a:"x"}; Object.assign(T,{b:"y"}); const X=()=><p className={T[k]}/>;', [], 1),
    ('const T={a:"x"}; const r=T; const X=()=><p className={T[k]}/>;', [], 1),
    ('const T={a:"x"}; patch(T); const X=()=><p className={T[k]}/>;', [], 1),
    ('const T={a:"x"}; const g=()=>{return T}; const X=()=><p className={T[k]}/>;', [], 1),
    ('const T={a:"x"}; delete T.a; const X=()=><p className={T[k]}/>;', [], 1),
    ('const T={a:"x"}; const X=()=><><p className={T[k]}/>{Object.keys(T).map(k=><i/>)}</>;', ['x'], 0),
    ('const T={a:"x"}; type K=keyof typeof T; export {T}; const X=()=><p className={T[k]}/>;', ['x'], 0),
    ('const T={a:{c:"x",n:1},b:{c:"y",n:2}}; const X=()=><p className={T[k].c}/>;', ['x', 'y'], 0),
    ('const T={a:{c:"x",n:1}}; const X=()=>{const t=T[k]; return <p className={t.c}/>};', [], 1),
    ('const T={a:"x",...o}; const X=()=><p className={T[k]}/>;', [], 1),
    ('function Card({className}){return <p className={className}/>}', [], 0),
    ('function Card({className="q"}){return <p className={cn("a",className)}/>}', ['a', 'q'], 0),
    ('function card({className}){return <p className={className}/>}', [], 1),
    ('function Card({className}){className="b"; return <p className={className}/>}', [], 1),
    ('function Card(props){return <p className={props.className}/>}', [], 0),
    ('function Card(props){return <p className={props.class}/>}', [], 1),
    ('function Card(props){const {className,...r}=props; return <p className={className}/>}', [], 0),
    ('function Card({tone:className}){return <p className={className}/>}', [], 1),
    ('function Card({tone}){return <p className={tone}/>}', [], 1),
    ('function Card({className,...rest}){return <p {...rest} className={className}/>}', [], 1),
    ('const Card=React.forwardRef<A,B>(({className},ref)=><p className={cn("a",className)}/>);', ['a'], 0),
    ('export default function({className}){return <p className={className}/>}', [], 0),
    ('function cn(...inputs){return twMerge(clsx(inputs))}', [], 0),
    ('export const cn=(...inputs: ClassValue[])=>twMerge(clsx(inputs));', [], 0),
    ('function cn(...inputs){return clsx(inputs)+" text-red-500"}', [], 1),
    ('function cn(base="q",...r){return clsx(base,r)}', ['q'], 0),
    ('Card({className:"a"})', ['a'], 0),
    ('Card({"className":x})', [], 1),
    ('const className=on?"a":"b"; Card({className})', ['a', 'b'], 0),
    ('Card({className})', [], 1),
    ('Card({[K]:"a"})', [], 1),
    ('const p={[K]:"a"}; Card(p)', [], 1),
    ('p["className"]="a"; p.cellClassName="b"; p.className=x', ['a', 'b'], 1),
    ('const c=[{headerClassName:"a",cellClassName:"b"}]', ['a', 'b'], 0),
    ('const c={classNames:{root:"a",x:y}}', ['a'], 1),
    ('const c={className:el.className, b:{className:el.getAttribute("class")}}', [], 0),
    ('Card.defaultProps={className:"a"}; Card.propTypes={className:PropTypes.string}', ['a'], 0),
    ('const X=()=><C classNames={{root:"a"}} iconClassName="b"/>', ['a', 'b'], 0),
    ('function f({className="a",cellClassName:c="b"}){}', ['a', 'b'], 0),
    ('css.includes(s); css.slice(0,n)', [], 0),
    ('css(s)', [], 1),
    ('css.div(s)', [], 1),
    ('styled.filter(s)', [], 1),
    ('const X=()=><p className={on?cn("a"):"b"}/>', ['a', 'b'], 0),
    ('const X=()=><p className={cn(`a ${cn("b")}`)}/>', ['a', 'b'], 0),
    ('const X=()=><p className={cn(on?cn("a",z):"b")}/>', ['a', 'b'], 1),
    ('const C1=cn("a",z); const X=()=><p className={C1}/>', ['a'], 1),
    ('const C1=cva("a",{variants:{v:{x:"b"}},compoundVariants:[{v:"x",className:"c"}]}); const X=()=><p className={C1}/>', ['a', 'b', 'c'], 0),
    ('import s from "./a.module.css"; const X=()=><p className={cn(s.t,"a")}/>', ['a'], 1),
    ('const T="tomato"; const X=()=><p fill={T} style={{color:T}}/>', [], 0),
    ('const a=b; const b=a; const X=()=><p className={a}/>', [], 1),
    ('const X=()=><p className={x.className}/>', [], 1),
]


@pytest.mark.parametrize(("code", "classes", "unread"), CASES)
def test_a_class_value_is_read_or_counted(code: str, classes: list[str], unread: int) -> None:
    source = jsx_facts(code, "A.tsx")
    assert sorted({f.raw for f in source.facts if f.kind == "class_token"}) == classes
    assert len([d for d in source.diagnostics if d.kind == "unanalyzed-expression"]) == unread


def _constants(count: int) -> str:
    chain = "".join(f"const x{i} = c ? x{i - 1} : x{i - 1};\n" for i in range(1, count))
    return f"const x0 = 'a';\n{chain}const A = () => <p className={{x{count - 1}}} />;\n"


@pytest.mark.parametrize("code", [
    _constants(3000),
    "const X = () => <p className={" + "`${" * 90 + "x" + "}`" * 90 + "} />;\n",
    "const X = () => <p className={" + "c ? " * 5000 + "x" + " : 'a'" * 5000 + "} />;\n",
])
def test_deep_values_end_as_not_read(code: str) -> None:
    assert [d.kind for d in jsx_facts(code, "A.tsx").diagnostics].count("unanalyzed-expression") >= 1


def test_a_long_constant_used_often_stays_bounded() -> None:
    code = "const x = '" + "a b c d e " * 2000 + "';\nconst X = () => <>" + "<p className={x} />" * 3000 + "</>;\n"
    assert len(jsx_facts(code, "A.tsx").facts) < 200_000


def _table(entries: int) -> str:
    return "const T = {" + ", ".join(f"k{i}: {{}}" for i in range(entries)) + "};\n"


@pytest.mark.parametrize("code", [
    "const T = { a: 'x' };\nconst v = " + "[" * 3000 + "T" + "]" * 3000 + ";\nconst X = () => <p className={T.a} />;\n",
    _table(3000) + "const X = () => <>" + "<p className={T[k].zz} />" * 3000 + "</>;\n",
    "import s from './a.module.css';\nconst T = {" + ", ".join(f"k{i}: s.a" for i in range(2000)) + "};\n"
    + "const X = () => <>" + "<p className={T[k]} />" * 3000 + "</>;\n",
    "import s from './" + "a.module.css?" * 40_000 + "';\nconst X = () => <p className={s.a} />;\n",
])
def test_large_input_ends_fast_and_is_not_clean(code: str) -> None:
    start = time.perf_counter()
    assert any(d.kind == "unanalyzed-expression" for d in jsx_facts(code, "A.tsx").diagnostics)
    assert time.perf_counter() - start < LIMIT_SECONDS
