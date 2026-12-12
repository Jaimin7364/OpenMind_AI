"use client";

import { useState } from "react";
import type { FormEvent } from "react";

type Source = {
  title: string;
  url: string;
  published_date: string | null;
};

type AskResponse = {
  answer: string;
  status: "answered" | "insufficient_evidence" | "error";
  sources: Source[];
  limitations: string[];
  conflicts_detected: boolean;
};

type ConversationTurn = {
  id: string;
  question: string;
  response?: AskResponse;
  error?: string;
};

const EXAMPLE_QUESTIONS = [
  "What is cloud computing?",
  "Compare Docker and virtual machines.",
  "How does evidence-based search work?",
];

const LIMITATION_MESSAGES: Record<string, string> = {
  insufficient_evidence: "There was not enough relevant evidence to answer.",
  evidence_excerpt_truncated:
    "A long passage was shortened for display; follow its source to read the full text.",
  discovery_not_connected:
    "Live search is not connected yet. The other answer modules are ready.",
  discovery_failed:
    "Live search failed. Please try again in a moment.",
  no_search_results:
    "No accessible pages were found for this question.",
  retrieval_failed:
    "The retrieved pages could not be ranked safely.",
  answer_construction_failed:
    "An answer could not be built from the retrieved evidence.",
  potential_conflicting_evidence:
    "Retrieved sources contain claims that may disagree.",
};

function isHttpUrl(value: string): boolean {
  if (value !== value.trim() || /\s/.test(value)) return false;
  try {
    const url = new URL(value);
    const hostname = url.hostname.toLowerCase().replace(/\.$/, "");
    if (
      hostname === "localhost"
      || hostname === "local"
      || hostname === "internal"
      || hostname.endsWith(".localhost")
      || hostname.endsWith(".local")
      || hostname.endsWith(".internal")
      || hostname.startsWith("[")
    ) {
      return false;
    }
    const octets = hostname.split(".").map(Number);
    if (
      octets.length === 4
      && octets.every((octet) => Number.isInteger(octet) && octet >= 0 && octet <= 255)
    ) {
      const [first, second] = octets;
      if (
        first === 0
        || first === 10
        || first === 127
        || (first === 169 && second === 254)
        || (first === 172 && second >= 16 && second <= 31)
        || (first === 192 && second === 168)
        || (first === 100 && second >= 64 && second <= 127)
        || first >= 224
      ) {
        return false;
      }
    }
    return (
      (url.protocol === "https:" || url.protocol === "http:")
      && Boolean(url.hostname)
      && !url.username
      && !url.password
    );
  } catch {
    return false;
  }
}

function isAskResponse(value: unknown): value is AskResponse {
  if (!isRecord(value)) return false;
  const response = value;
  if (
    typeof response.answer !== "string"
    || !["answered", "insufficient_evidence", "error"].includes(
      String(response.status),
    )
    || typeof response.conflicts_detected !== "boolean"
    || !Array.isArray(response.sources)
    || !Array.isArray(response.limitations)
    || !response.limitations.every((item) => typeof item === "string")
  ) {
    return false;
  }
  return response.sources.every((item: unknown) => {
    if (!isRecord(item)) return false;
    const source = item;
    return (
      typeof source.title === "string"
      && typeof source.url === "string"
      && isHttpUrl(source.url)
      && (source.published_date === null
        || typeof source.published_date === "string")
    );
  });
}

function isRecord(value: unknown): value is Record<string, unknown> {
  return value !== null && typeof value === "object" && !Array.isArray(value);
}

function isErrorResponse(value: unknown): value is { error: string } {
  return isRecord(value) && typeof value.error === "string";
}

export default function Home() {
  const [question, setQuestion] = useState("");
  const [turns, setTurns] = useState<ConversationTurn[]>([]);
  const [isLoading, setIsLoading] = useState(false);

  async function ask(rawQuestion: string) {
    const submittedQuestion = rawQuestion.trim();
    if (!submittedQuestion || isLoading) return;

    const id = crypto.randomUUID();
    setQuestion("");
    setIsLoading(true);
    setTurns((current) => [...current, { id, question: submittedQuestion }]);

    try {
      const result = await fetch("/api/ask", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ question: submittedQuestion }),
      });
      let payload: unknown;
      try {
        payload = await result.json();
      } catch {
        throw new Error("The answer service returned an unreadable response.");
      }

      if (!result.ok) {
        throw new Error(
          isErrorResponse(payload)
            ? payload.error
            : "The answer service could not complete the request.",
        );
      }
      if (!isAskResponse(payload)) {
        throw new Error("The answer service returned an unexpected response.");
      }
      setTurns((current) =>
        current.map((turn) => (turn.id === id ? { ...turn, response: payload } : turn)),
      );
    } catch (error) {
      setTurns((current) =>
        current.map((turn) =>
          turn.id === id
            ? {
                ...turn,
                error:
                  error instanceof Error
                    ? error.message
                    : "The request could not be completed.",
              }
            : turn,
        ),
      );
    } finally {
      setIsLoading(false);
    }
  }

  function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    void ask(question);
  }

  return (
    <main className="app-shell">
      <header className="topbar">
        <a className="brand" href="/" aria-label="OpenMind AI home">
          <span className="brand-mark" aria-hidden="true">O</span>
          <span>OpenMind<span className="brand-light"> AI</span></span>
        </a>
        <div className="prototype-label">
          <span className="status-dot" aria-hidden="true" />
          Evidence-first research
        </div>
      </header>

      <section className="workspace" aria-label="Research chat">
        {turns.length === 0 ? (
          <div className="welcome">
            <div className="eyebrow"><span /> Ask anything. Find everything.</div>
            <h1>Answers grounded<br />in real sources.</h1>
            <p className="welcome-copy">
              Ask a question and explore the evidence behind the answer.
              Sources and uncertainty stay in view.
            </p>
            <div className="suggestions" aria-label="Example questions">
              {EXAMPLE_QUESTIONS.map((example) => (
                <button
                  className="suggestion"
                  key={example}
                  type="button"
                  onClick={() => void ask(example)}
                  disabled={isLoading}
                >
                  <span aria-hidden="true">&gt;</span>
                  {example}
                </button>
              ))}
            </div>
            <div className="principle">
              <span className="principle-icon" aria-hidden="true">*</span>
              <span><strong>Evidence over guesswork.</strong> If sources disagree or evidence is thin, we will say so.</span>
            </div>
          </div>
        ) : (
          <div className="conversation" aria-live="polite">
            {turns.map((turn) => (
              <article className="exchange" key={turn.id}>
                <div className="question-row">
                  <span className="user-avatar" aria-hidden="true">Y</span>
                  <p>{turn.question}</p>
                </div>
                <div className="answer-row">
                  <span className="assistant-avatar" aria-hidden="true">O</span>
                  <div className="answer-content">
                    {turn.response ? (
                      <>
                        <div className="answer-heading">
                          <span className={`answer-status ${turn.response.status}`}>
                            {turn.response.status === "answered"
                              ? "Evidence-based answer"
                              : turn.response.status === "error"
                                ? "Answer service error"
                                : "Not enough evidence"}
                          </span>
                          {turn.response.conflicts_detected && (
                            <span className="conflict-badge">Possible conflict</span>
                          )}
                        </div>
                        <p className="answer-text">{turn.response.answer}</p>
                        {turn.response.limitations.length > 0 && (
                          <ul className="limitations">
                            {turn.response.limitations.map((limitation, index) => (
                              <li key={`${limitation}-${index}`}>
                                {LIMITATION_MESSAGES[limitation] ?? limitation}
                              </li>
                            ))}
                          </ul>
                        )}
                        {turn.response.sources.length > 0 && (
                          <section className="sources" aria-label="Sources">
                            <h2>Sources <span>{turn.response.sources.length}</span></h2>
                            <div className="source-list">
                              {turn.response.sources.map((source, index) => (
                                <a
                                  className="source-card"
                                  href={source.url}
                                  key={`${source.url}-${index}`}
                                  rel="noopener noreferrer"
                                  target="_blank"
                                >
                                  <span className="source-number">{index + 1}</span>
                                  <span className="source-details">
                                    <strong>{source.title || new URL(source.url).hostname}</strong>
                                    <span className="source-url">{new URL(source.url).hostname}</span>
                                    {source.published_date && (
                                      <span className="source-date">
                                        Published {source.published_date}
                                      </span>
                                    )}
                                  </span>
                                  <span className="external-link" aria-hidden="true">&gt;</span>
                                </a>
                              ))}
                            </div>
                          </section>
                        )}
                      </>
                    ) : turn.error ? (
                      <p className="error-message" role="alert">{turn.error}</p>
                    ) : (
                      <div className="loading-message" role="status">
                        <span className="loading-spinner" aria-hidden="true" />
                        <span>Searching and reviewing available evidence...</span>
                      </div>
                    )}
                  </div>
                </div>
              </article>
            ))}
            <div className="conversation-end" />
          </div>
        )}
      </section>

      <div className="composer-wrap">
        <form className="composer" onSubmit={handleSubmit}>
          <label className="sr-only" htmlFor="question">Ask a research question</label>
          <textarea
            autoComplete="off"
            id="question"
            maxLength={2000}
            onChange={(event) => setQuestion(event.target.value)}
            placeholder="Ask a question to research..."
            rows={1}
            value={question}
            disabled={isLoading}
          />
          <button
            className="send-button"
            type="submit"
            disabled={isLoading || !question.trim()}
            aria-label="Send question"
          >
            {isLoading ? <span className="loading-spinner" aria-hidden="true" /> : "Ask"}
          </button>
        </form>
        <p className="composer-note">
          Answers are built from retrieved passages, not generated by an AI model.
        </p>
      </div>
      <footer className="footer">
        <span>OpenMind AI <span className="footer-divider">/</span> Research with evidence</span>
        <span>Source content is untrusted and displayed as text.</span>
      </footer>
    </main>
  );
}
