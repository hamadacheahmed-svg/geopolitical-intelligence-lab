# Independent scoring check in R with the 'verification' and 'scoringRules' packages.
# Usage: Rscript --vanilla score_check.R <predictions.csv> <out.csv>
# predictions.csv: columns outcome and one or more p_* probability columns.
lib <- file.path(Sys.getenv("LOCALAPPDATA"), "R", "win-library", "4.4")
if (dir.exists(lib)) .libPaths(c(lib, .libPaths()))
suppressMessages({ library(verification); library(scoringRules) })
args <- commandArgs(trailingOnly = TRUE)
d <- read.csv(args[1])
cols <- grep("^p_", names(d), value = TRUE)
rows <- lapply(cols, function(cl) {
  p <- d[[cl]]; y <- d$outcome
  b <- verification::brier(y, p, bins = FALSE)
  pc <- pmin(pmax(p, 1e-15), 1 - 1e-15)
  # log score: scoringRules' logs for a Bernoulli outcome = binomial with size 1
  ls <- mean(scoringRules::logs_binom(y, size = 1, prob = pc))
  auc <- verification::roc.area(y, p)$A
  data.frame(model = sub("^p_", "", cl), n = length(y), brier = b$bs, log_loss = ls, roc_auc = auc)
})
write.csv(do.call(rbind, rows), args[2], row.names = FALSE)
cat("R_SCORE_OK verification", as.character(packageVersion("verification")),
    "scoringRules", as.character(packageVersion("scoringRules")), "\n")
