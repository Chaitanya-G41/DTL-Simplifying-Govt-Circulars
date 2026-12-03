import { useState } from 'react'

export default function EligibilityCheck({ appliesTo = [] }) {
  const questions = appliesTo.slice(0, 3)
  const [answers, setAnswers] = useState({})

  if (!questions.length) return null

  const setChoice = (idx, val) => {
    setAnswers((prev) => ({ ...prev, [idx]: val }))
  }

  const answeredCount = Object.keys(answers).length
  const anyNo = Object.values(answers).includes('no')
  const allYes = answeredCount === questions.length && Object.values(answers).every((v) => v === 'yes')

  return (
    <section className="card">
      <div className="card-header-row">
        <h2>Quick Check: Does This Apply to Me?</h2>
        <span className="status-pill status-warn">Helper only</span>
      </div>
      <p className="muted" style={{ marginTop: 0 }}>
        Answer up to {questions.length} points taken directly from the circular&apos;s eligibility
        section.
      </p>

      <div className="list-stack">
        {questions.map((item, idx) => (
          <div key={idx} className="item-box">
            <div style={{ marginBottom: 8 }}>
              <strong>Q{idx + 1}.</strong> Does this match your situation: <em>{item.text}</em>?
            </div>
            <div className="row-actions">
              {['yes', 'no', 'unsure'].map((choice) => (
                <button
                  key={choice}
                  type="button"
                  className={`btn btn-sm ${answers[idx] === choice ? 'btn-primary' : ''}`}
                  onClick={() => setChoice(idx, choice)}
                >
                  {choice === 'yes' ? 'Yes' : choice === 'no' ? 'No' : 'Not sure'}
                </button>
              ))}
            </div>
          </div>
        ))}
      </div>

      {answeredCount > 0 && (
        <div style={{ marginTop: 12 }}>
          {anyNo ? (
            <span className="status-pill status-warn">
              You marked No on at least one rule — confirm eligibility in the original circular.
            </span>
          ) : allYes ? (
            <span className="status-pill status-ok">
              Matches all checked points — verify full conditions in the original circular.
            </span>
          ) : (
            <span className="status-pill status-warn">
              Some points are unsure — check the original circular or ask the issuing office.
            </span>
          )}
        </div>
      )}
    </section>
  )
}
