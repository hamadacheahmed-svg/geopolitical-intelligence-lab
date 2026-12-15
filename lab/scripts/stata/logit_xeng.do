* Cross-engine logit, Stata implementation. Run in batch mode from the run folder,
* which contains panel.csv. Writes coef_stata.csv.
version 19
clear all
set more off
import delimited using "panel.csv", clear varnames(1) case(preserve)
logit y_next log_sb_1 log_sb_3 any_sb_12, tolerance(1e-10) ltolerance(1e-12)
matrix b = e(b)
matrix V = e(V)
local names : colnames b
local k = colsof(b)
file open fh using "coef_stata.csv", write replace
file write fh "term,estimate,std_error,n,loglik,converged" _n
forvalues i = 1/`k' {
    local nm : word `i' of `names'
    if "`nm'" == "_cons" local nm "const"
    file write fh "`nm'," %21.15g (b[1,`i']) "," %21.15g (sqrt(V[`i',`i'])) "," (e(N)) "," %21.15g (e(ll)) "," (e(converged)) _n
}
file close fh
display "STATA_OK " c(stata_version) " " c(edition_real)
