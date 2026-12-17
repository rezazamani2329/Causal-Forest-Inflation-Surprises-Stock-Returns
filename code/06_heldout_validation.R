# %% [markdown]
# # Step 6: Held-out years — does the forest's ranking of exposed stocks hold up out of sample?
#
# The 16 sample years (2010–2025) are split at random into **4 folds of 4 whole years**. For each
# fold, every ranking rule is trained on the other 12 years and scores the stocks in the held-out
# years. The held-out years are then evaluated with doubly robust scores from a separate
# evaluation forest fitted on those years only. Repeating this over several random year
# partitions shows how much the answer depends on which years are held out (Tables 6, 7A, 10).
#
# **Ranking target = predicted loss.** Each rule ranks stocks from most to least hurt by a hot
# surprise. RATE/AUTOC is computed on the *negated* DR scores, so a **positive AUTOC means the
# stocks ranked most exposed really do lose more than average** on hot news (and gain more on
# cool news).
#
# Ranking rules (Table 10):
# - **Causal forest**: −tau(x) from a clustered causal forest trained on the other years.
# - **Linear model**: OLS of y on X, z and z × X (all moderators), predicted loss = −(b_z + X·b_zX).
# - **Lasso**: R-learner lasso of the residualized return on the residualized surprise × [1, X].
# - **Market beta**: highest `MktBeta` first. **Duration**: lowest B/M first.
# - **Random**: random priorities.
#
# Outputs: `results/forest/heldout_*.csv` and held-out predictions in `data/forest/` (used for the
# hedge portfolio in step 7).

# %%
suppressMessages({library(grf); library(arrow); library(data.table); library(glmnet)})
ROOT <- normalizePath(getwd()); while (!dir.exists(file.path(ROOT, ".git"))) ROOT <- dirname(ROOT)
DF <- file.path(ROOT, "data/forest"); RES <- file.path(ROOT, "results/forest")
HO_TREES <- as.integer(Sys.getenv("HO_TREES", "400"))
P_MAIN <- as.integer(Sys.getenv("P_MAIN", "5")); P_OTHER <- as.integer(Sys.getenv("P_OTHER", "2"))
THREADS <- max(1, parallel::detectCores() - 2)

CHARS <- c("r2_1","r12_2","r12_7","r36_13","ST_REV","LT_Rev","Investment","NOA","DPI2A","NI",
           "PROF","ATO","CTO","FC2Y","OP","PM","RNA","ROA","ROE","SGA2S","D2A","AC","OA","OL","PCM",
           "A2ME","BEME","C","CF","CF2P","D2P","E2P","Q","S2P","Lev",
           "AT","Beta","IdioVol","LME","LTurnover","MktBeta","Rel2High","Resid_Var","Spread","SUV","Variance")
MACRO <- c("infl_yoy","hi_infl","tight","fedfunds","vix","recession","tms","dfy","dp")
LIN <- setdiff(c(CHARS, MACRO), c("Resid_Var", "recession"))  # see step 4
p <- as.data.table(read_parquet(file.path(DF, "panel.parquet")))
p[, cl := as.integer(factor(cpi_date))]
X <- as.matrix(p[, c(CHARS, MACRO), with = FALSE])
XL <- scale(as.matrix(p[, LIN, with = FALSE]))
YEARS <- sort(unique(p$year))
cat("N =", nrow(p), "| years:", length(YEARS), "| trees per forest:", HO_TREES, "\n")

# %% [markdown]
# ## Helpers

# %%
fit_rules <- function(tr, te, Y, W) {
  f <- causal_forest(X[tr, ], Y[tr], W[tr], clusters = p$cl[tr], num.trees = HO_TREES,
                     num.threads = THREADS, seed = 1)
  tau_cf <- predict(f, X[te, ])$predictions
  # fully interacted linear model
  Wc <- W[tr] - mean(W[tr])
  D <- cbind(1, XL[tr, ], Wc, Wc * XL[tr, ])
  b <- qr.coef(qr(D), Y[tr]); b[is.na(b)] <- 0
  k <- ncol(XL); bw <- b[k + 2]; bwx <- b[(k + 3):(2 * k + 2)]
  tau_lin <- as.numeric(bw + XL[te, ] %*% bwx)
  # R-learner lasso using the training forest's nuisance estimates
  yt <- Y[tr] - f$Y.hat; wt <- W[tr] - f$W.hat
  Z <- cbind(1, XL[tr, ]) * wt
  folds <- as.integer(factor(p$cl[tr] %% 5))
  las <- cv.glmnet(Z, yt, foldid = folds, intercept = FALSE, standardize = FALSE,
                   penalty.factor = c(0, rep(1, k)))
  bl <- as.numeric(coef(las, s = "lambda.1se"))[-1]
  tau_las <- as.numeric(cbind(1, XL[te, ]) %*% bl)
  data.table(idx = te, tau_cf = tau_cf, tau_lin = tau_lin, tau_las = tau_las)
}

eval_scores <- function(te, Y, W) {
  e <- causal_forest(X[te, ], Y[te], W[te], clusters = p$cl[te], num.trees = HO_TREES,
                     num.threads = THREADS, seed = 2)
  get_scores(e, num.trees.for.weights = 200)
}

rate <- function(dr, pri, cl, target = "AUTOC") {
  r <- rank_average_treatment_effect.fit(-dr, pri, target = target, clusters = cl, R = 200)
  # with two priority columns grf returns (rule 1, rule 2, rule 1 - rule 2): keep the difference
  c(est = tail(r$estimate, 1), se = tail(r$std.err, 1))
}

cl_mean <- function(x, cl) {  # mean and date-clustered SE
  m <- mean(x); s <- tapply(x - m, cl, sum)
  c(mean = m, se = sqrt(sum(s^2)) / length(x) * sqrt(length(s) / (length(s) - 1)))
}

# %% [markdown]
# ## Run the held-out exercise for one specification

# %%
run_heldout <- function(name, yvar, zvar, P) {
  Y <- p[[yvar]] * 1e4; W <- p[[zvar]]
  ok <- !is.na(Y)
  auto <- list(); gates <- list(); preds <- list(); toc <- NULL
  for (part in seq_len(P)) {
    t0 <- Sys.time()
    set.seed(1000 + part)
    fold_of_year <- setNames(sample(rep(1:4, length.out = length(YEARS))), YEARS)
    fy <- fold_of_year[as.character(p$year)]
    held <- list()
    for (k in 1:4) {
      tr <- which(ok & fy != k); te <- which(ok & fy == k)
      h <- fit_rules(tr, te, Y, W)
      h[, dr := eval_scores(te, Y, W)]
      h[, fold := k]
      held[[k]] <- h
    }
    h <- rbindlist(held)
    h[, `:=`(cl = p$cl[idx], beta = p$MktBeta[idx], dur = -p$BEME[idx], hi = p$hi_infl[idx])]
    set.seed(part); h[, rnd := runif(.N)]
    pri <- list(forest = -h$tau_cf, linear = -h$tau_lin, lasso = -h$tau_las, beta = h$beta,
                duration = h$dur, random = h$rnd)
    for (r in names(pri)) {
      a <- rate(h$dr, pri[[r]], h$cl)
      auto[[length(auto) + 1]] <- data.table(spec = name, partition = part, rule = r, autoc = a[1], se = a[2])
    }
    for (r in c("linear", "lasso", "beta", "duration")) {
      a <- rate(h$dr, cbind(pri$forest, pri[[r]]), h$cl)
      auto[[length(auto) + 1]] <- data.table(spec = name, partition = part, rule = paste0("forest-", r), autoc = a[1], se = a[2])
    }
    q <- rate(h$dr, pri$forest, h$cl, target = "QINI")
    auto[[length(auto) + 1]] <- data.table(spec = name, partition = part, rule = "forest_qini", autoc = q[1], se = q[2])
    if (part == 1) {
      r1 <- rank_average_treatment_effect.fit(-h$dr, pri$forest, clusters = h$cl, R = 200)
      toc <- data.table(spec = name, r1$TOC)
    }
    # GATES by predicted-loss quintile, within held-out fold (Q5 = most exposed)
    h[, q := cut(frank(-tau_cf, ties.method = "random") / .N, seq(0, 1, .2), labels = FALSE), by = fold]
    for (qq in 1:5) for (reg in c("all", "high", "low")) {
      s <- h[q == qq & (reg == "all" | (reg == "high" & hi == 1) | (reg == "low" & hi == 0))]
      m <- cl_mean(s$dr, s$cl)
      gates[[length(gates) + 1]] <- data.table(spec = name, partition = part, q = qq, regime = reg, eff = m[1], se = m[2])
    }
    for (reg in c("all", "high", "low")) {
      s <- h[(q %in% c(1, 5)) & (reg == "all" | (reg == "high" & hi == 1) | (reg == "low" & hi == 0))]
      cm <- s[, .(d = mean(dr[q == 5]) - mean(dr[q == 1])), by = cl]  # per-date Q5-Q1, then mean over dates
      gates[[length(gates) + 1]] <- data.table(spec = name, partition = part, q = 51, regime = reg,
                                               eff = mean(cm$d, na.rm = TRUE), se = sd(cm$d, na.rm = TRUE) / sqrt(sum(!is.na(cm$d))))
    }
    preds[[part]] <- h[, .(idx, partition = part, tau_cf, tau_lin, tau_las, dr)]
    cat(sprintf("%s partition %d: forest AUTOC %.2f (%.2f) | %.1f min\n", name, part,
                auto[[length(auto) - 10]]$autoc, auto[[length(auto) - 10]]$se,
                as.numeric(difftime(Sys.time(), t0, units = "mins"))))
  }
  auto <- rbindlist(auto); gates <- rbindlist(gates); preds <- rbindlist(preds)
  preds[, `:=`(permno = p$permno[idx], cpi_date = p$cpi_date[idx])]
  write_parquet(preds, file.path(DF, paste0("heldout_", name, ".parquet")))
  fwrite(auto, file.path(RES, paste0("heldout_autoc_", name, ".csv")))
  fwrite(gates, file.path(RES, paste0("heldout_gates_", name, ".csv")))
  if (!is.null(toc)) fwrite(toc, file.path(RES, paste0("heldout_toc_", name, ".csv")))
  list(auto = auto, gates = gates)
}

# %% [markdown]
# ## Main specification (core, day 0) and the parallel specifications

# %%
SPECS <- list(list("core_d0", "x_d0", "core_z", P_MAIN), list("core_d01", "x_d01", "core_z", P_OTHER),
              list("head_d0", "x_d0", "head_z", P_OTHER), list("head_d01", "x_d01", "head_z", P_OTHER))
only <- Sys.getenv("HO_ONLY", "")  # for quick tests
if (nzchar(only)) SPECS <- Filter(function(s) s[[1]] %in% strsplit(only, ",")[[1]], SPECS)
out <- list()
for (s in SPECS) {  # resumable: a finished specification is loaded from its saved results
  fa <- file.path(RES, paste0("heldout_autoc_", s[[1]], ".csv")); fg <- file.path(RES, paste0("heldout_gates_", s[[1]], ".csv"))
  if (file.exists(fa) && file.exists(fg) && max(fread(fa)$partition) == s[[4]]) {
    out[[s[[1]]]] <- list(auto = fread(fa), gates = fread(fg)); cat("loaded saved results:", s[[1]], "\n")
  } else out[[s[[1]]]] <- do.call(run_heldout, unname(s))
}

# %% [markdown]
# ## Table 6 / Table 10: AUTOC across partitions (positive = ranking finds the most-hurt stocks)

# %%
auto <- rbindlist(lapply(out, `[[`, "auto"))
t10 <- auto[, .(median = median(autoc), q25 = quantile(autoc, .25), q75 = quantile(autoc, .75),
                min = min(autoc), max = max(autoc), positive = sum(autoc > 0), P = .N,
                median_se = median(se), signif_pos = sum(autoc / se > 1.96)), by = .(spec, rule)]
fwrite(t10, file.path(RES, "heldout_table10.csv"))
print(t10, digits = 3)

# %% [markdown]
# ## Table 7A: GATES by predicted-loss quintile (median over partitions; bp per SD)

# %%
g <- rbindlist(lapply(out, `[[`, "gates"))
t7 <- g[, .(eff = median(eff), se = median(se), q5_below_q1 = sum(eff < 0)), by = .(spec, regime, q)]
fwrite(t7, file.path(RES, "heldout_table7A.csv"))
print(dcast(t7, spec + regime ~ q, value.var = "eff"), digits = 3)
