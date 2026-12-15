* Cross-engine logit, SPSS implementation. The working folder contains panel.csv.
* Coefficients are captured with OMS as OXML (full precision) in coef_spss.xml.
SET DECIMAL=DOT.
GET DATA /TYPE=TXT /FILE='panel.csv' /ENCODING='UTF8' /DELIMITERS=',' /QUALIFIER='"'
  /ARRANGEMENT=DELIMITED /FIRSTCASE=2
  /VARIABLES=iso3 A3 month A7 year F4.0 sb_n F8.0 log_sb_1 F40.16 log_sb_3 F40.16 any_sb_12 F3.0 y_next F3.0.
OMS /SELECT TABLES /IF COMMANDS=['Logistic Regression'] SUBTYPES=['Variables in the Equation']
  /DESTINATION FORMAT=OXML OUTFILE='coef_spss.xml'.
LOGISTIC REGRESSION VARIABLES y_next
  /METHOD=ENTER log_sb_1 log_sb_3 any_sb_12
  /CRITERIA=ITERATE(100) BCON(0.0000000001) LCON(0) EPS(0.00000001) CUT(0.5).
OMSEND.
