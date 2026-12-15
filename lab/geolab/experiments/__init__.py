from . import (exp001_cross_engine_logit, exp002_forecast_evaluation, exp003_spatial_hotspots,
               exp004_actor_network, exp005_quality_control)

REGISTRY = {
    "exp001": exp001_cross_engine_logit,
    "exp002": exp002_forecast_evaluation,
    "exp003": exp003_spatial_hotspots,
    "exp004": exp004_actor_network,
    "exp005": exp005_quality_control,
}
