# Cross-engine logit, R implementation (base R only).
# Usage: Rscript --vanilla logit_xeng.R <panel.csv> <out.csv>
args <- commandArgs(trailingOnly = TRUE)
d <- read.csv(args[1], stringsAsFactors = FALSE)
m <- glm(y_next ~ log_sb_1 + log_sb_3 + any_sb_12, data = d, family = binomial(link = "logit"),
         control = glm.control(epsilon = 1e-12, maxit = 100))
s <- summary(m)$coefficients
term <- rownames(s)
term[term == "(Intercept)"] <- "const"
out <- data.frame(term = term, estimate = s[, 1], std_error = s[, 2], n = nobs(m),
                  loglik = as.numeric(logLik(m)), converged = m$converged)
write.csv(out, args[2], row.names = FALSE)
cat("R_OK", R.version.string, "\n")
