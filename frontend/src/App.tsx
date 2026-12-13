import { useEffect, useState } from "react";
import {
  ShieldCheck,
  Code2,
  GitBranch,
  ArrowUpRight,
  ScanLine,
  Download,
  Clock,
  Sun,
  Moon,
  ChevronRight,
  LoaderCircle,
} from "lucide-react";
type Finding = {
  rule: string;
  path: string;
  line: number;
  severity: string;
  title: string;
  recommendation: string;
};
type Audit = {
  id: string;
  name: string;
  created: string;
  findings: Finding[];
  score: number;
  files: number;
  lines: number;
  duration_ms: number;
  counts: Record<string, number>;
};
const sample = `import pickle\nimport subprocess\n\ndef load_user(payload):\n    return pickle.loads(payload)\n\ndef query(expression):\n    return eval(expression)\n\ndef backup(name):\n    subprocess.run(name, shell=True)\n`;
export default function App() {
  const [audits, setAudits] = useState<Audit[]>([]),
    [active, setActive] = useState<Audit | null>(null),
    [source, setSource] = useState(sample),
    [filename, setFilename] = useState("service.py"),
    [repo, setRepo] = useState(""),
    [key, setKey] = useState(""),
    [busy, setBusy] = useState(""),
    [error, setError] = useState(""),
    [filter, setFilter] = useState("all"),
    [light, setLight] = useState(false),
    [explanation, setExplanation] = useState("");
  async function api(path: string, method = "GET", body?: unknown) {
    const r = await fetch("/api" + path, {
      method,
      headers: { "Content-Type": "application/json", "X-API-Key": key },
      body: body ? JSON.stringify(body) : undefined,
    });
    if (!r.ok) {
      let message = "API indisponível";
      try {
        message = JSON.stringify((await r.json()).detail);
      } catch {}
      throw new Error(message);
    }
    return r.json();
  }
  async function history() {
    try {
      const a = await api("/audits");
      setAudits(a);
      if (!active && a.length) setActive(a[0]);
    } catch (e) {
      setError(String(e));
    }
  }
  useEffect(() => {
    void history();
  }, []);
  async function scan(github = false) {
    setBusy("scan");
    setError("");
    setExplanation("");
    try {
      const a = await api(
        github ? "/github" : "/audits",
        "POST",
        github
          ? { repository: repo }
          : { name: filename, files: { [filename]: source } },
      );
      setActive(a);
      await history();
    } catch (e) {
      setError(String(e));
    } finally {
      setBusy("");
    }
  }
  function download() {
    if (!active) return;
    const u = URL.createObjectURL(
      new Blob([JSON.stringify(active, null, 2)], { type: "application/json" }),
    );
    const a = document.createElement("a");
    a.href = u;
    a.download = "audit-report.json";
    a.click();
    URL.revokeObjectURL(u);
  }
  const findings =
    active?.findings.filter((f) => filter === "all" || f.severity === filter) ||
    [];
  return (
    <div className={light ? "app light" : "app"}>
      <aside>
        <div className="brand">
          <ShieldCheck /> SENTINEL<span>CODE INTELLIGENCE</span>
        </div>
        <div className="workspace">
          WORKSPACE<span>Independent engineering</span>
        </div>
        <nav>
          <a href="#review">
            <ScanLine size={18} /> Code review <ChevronRight size={14} />
          </a>
          <a href="#history">
            <Clock size={18} /> Audit history
          </a>
          <a href="#sources">
            <GitBranch size={18} /> Source intake
          </a>
        </nav>
        <div className="aside-foot">
          <span className="online" /> Local analysis engine
          <p>Read-only • no code execution</p>
          <button onClick={() => setLight(!light)}>
            {light ? <Moon size={16} /> : <Sun size={16} />} Alternar tema
          </button>
        </div>
      </aside>
      <main>
        <header>
          <span>ENGINEERING / SECURITY POSTURE</span>
          <label className="key">
            API key{" "}
            <input
              aria-label="API key"
              type="password"
              value={key}
              onChange={(e) => setKey(e.target.value)}
              placeholder="Opcional em localhost"
            />
          </label>
        </header>
        <section className="hero" id="review">
          <div>
            <div className="eyebrow">STATIC ANALYSIS + OPTIONAL LOCAL AI</div>
            <h1>
              Confidence in
              <br />
              <em>every commit.</em>
            </h1>
            <p>
              Inspecione o código. Entenda os riscos.
              <br />
              Transforme evidências em melhorias concretas.
            </p>
          </div>
          <div className="hero-mark">
            <ShieldCheck size={84} />
            <span>
              DETERMINISTIC
              <br />
              BY DESIGN
            </span>
          </div>
        </section>
        <div className="notice">
          Projeto independente com assistência de IA. Regras heurísticas reais;
          explicações com Ollama exigem configuração. Não é certificação de
          segurança.
        </div>
        {error && (
          <div role="alert" className="error">
            {error}
            <button onClick={() => void history()}>Reconectar</button>
          </div>
        )}
        <section className="stats">
          <article>
            <small>QUALITY INDEX</small>
            <strong>
              {active?.score ?? "—"}
              <i>/100</i>
            </strong>
            <span>Índice ponderado por regras</span>
          </article>
          <article>
            <small>FINDINGS</small>
            <strong>{active?.findings.length ?? "—"}</strong>
            <span>Ocorrências para revisão</span>
          </article>
          <article>
            <small>ANALYZED FILES</small>
            <strong>{active?.files ?? "—"}</strong>
            <span>{active?.lines ?? 0} linhas inspecionadas</span>
          </article>
          <article>
            <small>ANALYSIS TIME</small>
            <strong>
              {active?.duration_ms ?? "—"}
              <i> ms</i>
            </strong>
            <span>Tempo medido no backend</span>
          </article>
        </section>
        <div className="columns">
          <section className="panel intake" id="sources">
            <div className="panel-title">
              <h2>
                <Code2 size={18} /> Source intake
              </h2>
              <span>01</span>
            </div>
            <label>
              Nome do arquivo
              <input
                value={filename}
                onChange={(e) => setFilename(e.target.value)}
                placeholder="service.py"
              />
            </label>
            <label>
              Código para análise
              <textarea
                spellCheck={false}
                value={source}
                onChange={(e) => setSource(e.target.value)}
                aria-label="Código-fonte"
              />
            </label>
            <button
              className="primary"
              disabled={!!busy || !source}
              onClick={() => void scan()}
            >
              {busy === "scan" ? (
                <LoaderCircle className="spin" size={17} />
              ) : (
                <ScanLine size={17} />
              )}{" "}
              Executar auditoria <ArrowUpRight size={17} />
            </button>
            <div className="divider">OU IMPORTE UM REPOSITÓRIO PÚBLICO</div>
            <input
              aria-label="Repositório GitHub"
              value={repo}
              onChange={(e) => setRepo(e.target.value)}
              placeholder="owner/repository"
            />
            <button
              className="secondary"
              disabled={!!busy || !repo}
              onClick={() => void scan(true)}
            >
              <GitBranch size={16} /> Analisar GitHub
            </button>
            <small className="muted">
              Até 50 arquivos suportados / 1 MB. Nenhum código é executado ou
              armazenado.
            </small>
            <button
              className="secondary"
              disabled={!!busy}
              onClick={async () => {
                setBusy("osv");
                try {
                  const r = await api("/dependencies", "POST", {
                    requirements: source,
                  });
                  setExplanation(JSON.stringify(r, null, 2));
                } catch (e) {
                  setError(String(e));
                } finally {
                  setBusy("");
                }
              }}
            >
              Consultar pins no OSV
            </button>
            <small className="muted">
              Cole requirements.txt acima. Ao consultar, apenas nomes e versões
              são enviados ao serviço público OSV.
            </small>
          </section>
          <section className="panel findings">
            <div className="panel-title">
              <h2>Review findings</h2>
              <button
                disabled={!active}
                onClick={download}
                aria-label="Exportar relatório"
              >
                <Download size={18} />
              </button>
            </div>
            <div className="filters">
              {["all", "critical", "high", "medium", "low"].map((f) => (
                <button
                  key={f}
                  className={filter === f ? "selected" : ""}
                  onClick={() => setFilter(f)}
                >
                  {f}
                </button>
              ))}
            </div>
            {!active ? (
              <div className="empty">
                <ShieldCheck size={40} />
                <h3>Pronto para inspecionar</h3>
                <p>Execute o exemplo sintético ou forneça código autorizado.</p>
              </div>
            ) : !findings.length ? (
              <div className="empty">Nenhuma ocorrência neste filtro.</div>
            ) : (
              findings.map((f, i) => (
                <details key={i} className="finding">
                  <summary>
                    <span className={"badge " + f.severity}>{f.severity}</span>
                    <strong>{f.title}</strong>
                    <ChevronRight size={16} />
                  </summary>
                  <div className="location">
                    {f.path}:{f.line} · {f.rule} · heurística
                  </div>
                  <p>{f.recommendation}</p>
                </details>
              ))
            )}
            <button
              className="secondary"
              disabled={!active || !!busy}
              onClick={async () => {
                setBusy("explain");
                try {
                  const r = await api(
                    "/audits/" + active!.id + "/explain",
                    "POST",
                  );
                  setExplanation(`[${r.mode}] ${r.text}`);
                } catch (e) {
                  setError(String(e));
                } finally {
                  setBusy("");
                }
              }}
            >
              Explicar plano de correção
            </button>
            {explanation && <pre className="explanation">{explanation}</pre>}
          </section>
        </div>
        <section className="panel history" id="history">
          <div className="panel-title">
            <h2>Audit timeline</h2>
            <button onClick={() => void history()}>Atualizar</button>
          </div>
          {!audits.length ? (
            <p className="muted">
              O histórico será criado após sua primeira auditoria.
            </p>
          ) : (
            audits.map((a) => (
              <button
                className={
                  "history-row " + (active?.id === a.id ? "active" : "")
                }
                key={a.id}
                onClick={() => {
                  setActive(a);
                  setExplanation("");
                }}
              >
                <span>
                  <GitBranch size={16} />
                  {a.name}
                </span>
                <span>{a.findings.length} findings</span>
                <span>{a.score}/100</span>
                <time>{new Date(a.created).toLocaleString("pt-BR")}</time>
                <ArrowUpRight size={16} />
              </button>
            ))
          )}
        </section>
        <footer>
          SENTINEL / AI CODE AUDITOR{" "}
          <span>Source stays private. Evidence stays useful.</span>
        </footer>
      </main>
    </div>
  );
}
