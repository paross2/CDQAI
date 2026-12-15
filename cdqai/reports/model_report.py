# CDQAI file version: 2.6.0
from __future__ import annotations
import logging
import pandas as pd
from cdqai.core.config import CDQAIConfig
from cdqai.data.dataset import CrashDataset

def write_model_outputs(dataset: CrashDataset, scores: pd.DataFrame, config: CDQAIConfig, logger: logging.Logger) -> None:
    outputs=config.raw.get("outputs",{}); mfn=config.raw["fields"]["normalized_mfn_field"]; narrative=config.raw["fields"]["narrative_text_field"]
    scores_file=config.evidence_path(outputs.get("model_scores_file","model_scores.csv")); top_file=config.evidence_path(outputs.get("top_model_anomalies_file","top_model_anomalies.csv")); top_n=int(outputs.get("top_model_anomalies_rows",1000))
    if len(scores) != len(dataset.merged) or scores[mfn].astype(str).tolist() != dataset.merged[mfn].astype(str).tolist():
        raise ValueError("Model score rows do not align with narrative previews")
    # Preserve row-specific coverage for duplicate MFNs instead of multiplying rows.
    output=scores.copy()
    output["NarrativePreview"]=dataset.merged[narrative].fillna("").astype(str).str.slice(0,500).to_numpy()
    logger.info("Writing model scores: %s", scores_file); output.to_csv(scores_file,index=False)
    logger.info("Writing top model anomalies: %s", top_file); output.sort_values("ModelEnsembleScore",ascending=False).head(top_n).to_csv(top_file,index=False)
