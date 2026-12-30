import { BrainCircuit, Database, ArrowRight } from 'lucide-react'
import XAIExplanation from './XAIExplanation.jsx'
import LocalExplanation from './LocalExplanation.jsx'

export default function ExplainableAI({
  activeDataset,
  trained,
  prediction,
  onNavigate
}) {

  const panel = 'rounded-2xl border border-slate-800 bg-[#101827] p-6'

  const button = 'mt-5 flex items-center gap-2 rounded-xl bg-violet-600 px-5 py-3 text-sm font-semibold hover:bg-violet-500'

  const id = activeDataset?.dataset_id

  const report = trained?.dataset_id === id
    ? trained?.report
    : null

  const currentPrediction =
    report &&
    prediction?.dataset_id === id &&
    prediction?.model_id === trained?.model_id
      ? prediction
      : null

  return (
    <div className="space-y-6">

      <section className={panel}>

        <h2 className="flex items-center gap-3 text-2xl font-bold">
          <BrainCircuit className="text-violet-400"/>
          Explainable AI
        </h2>

        <p className="mt-3 text-slate-400">
          Understand how machine learning models use
          your data to generate predictions.
        </p>

        {activeDataset && (
          <p className="mt-4 break-all text-sm text-violet-300">
            Active dataset: {activeDataset.filename}
          </p>
        )}

      </section>

      {!id ? (

        <section className={panel}>

          <Database size={36} className="text-violet-400"/>

          <h3 className="mt-4 text-xl font-semibold">
            No active dataset
          </h3>

          <button
            className={button}
            onClick={() => onNavigate('Dataset Management')}
          >
            Load Dataset <ArrowRight size={18}/>
          </button>

        </section>

      ) : !report ? (

        <section className={panel}>

          <h3 className="text-xl font-semibold">
            No trained model available
          </h3>

          <p className="mt-3 text-sm text-slate-400">
            Train a model for this dataset to unlock
            explainability insights.
          </p>

          <button
            className={button}
            onClick={() => onNavigate('Predictive Analytics')}
          >
            Train Model <ArrowRight size={18}/>
          </button>

        </section>

      ) : (

        <>

          <section className={panel}>

            <h3 className="text-lg font-semibold">
              Active Model Summary
            </h3>

            <div className="mt-5 grid gap-4 md:grid-cols-3">

              {[
                ['Selected Model', report.best_model],
                ['Target Column', report.target],
                ['Problem Type', report.problem_type]
              ].map(([label,value]) => (

                <div key={label}
                  className="rounded-xl bg-slate-900 p-4">

                  <p className="text-xs text-slate-400">
                    {label}
                  </p>

                  <p className="mt-2 font-bold text-violet-300">
                    {value}
                  </p>

                </div>

              ))}

            </div>

          </section>

          <XAIExplanation report={report}/>

          {currentPrediction ? (

            <LocalExplanation prediction={currentPrediction}/>

          ) : (

            <section className={panel}>

              <h3 className="text-lg font-semibold">
                Individual Prediction Explanation
              </h3>

              <p className="mt-3 text-sm text-slate-400">
                Generate a prediction to understand
                individual feature effects.
              </p>

              <button
                className={button}
                onClick={() => onNavigate('Predictive Analytics')}
              >
                Generate Prediction <ArrowRight size={18}/>
              </button>

            </section>

          )}

        </>

      )}

    </div>
  )
}
