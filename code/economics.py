"""One set of assumptions and a single exact D10/D1 threshold calculation."""
import numpy as np

TICKET, SPARSE_RENT, FIXED, MARGIN, DEFAULT_K = 15., 8000., 12000., .70, 2.


def rents(k):
    return SPARSE_RENT * np.power(k, np.linspace(0, 1, 10))


def adjusted_visits(tab):
    return tab.V.to_numpy() * (1 + .5*(tab.t.to_numpy()-2))


def profits(tab, c, m=MARGIN, fixed=FIXED, k=DEFAULT_K):
    return c*TICKET*m*adjusted_visits(tab) - tab.M.to_numpy()*(rents(k)+fixed)


def threshold(tab, c, m=MARGIN, fixed=FIXED):
    v = adjusted_visits(tab)
    a, b = tab.M.iloc[[0,-1]]
    if min(a,b) <= 0:
        raise ValueError("Exposure must be positive")
    # Solve profit_10(k) - profit_1(k) = 0, including unequal observation spans.
    return (c*TICKET*m*(v[-1]-v[0]) + a*(SPARSE_RENT+fixed) - b*fixed)/(b*SPARSE_RENT)


def calibration(tab):
    rate = (tab.V/tab.M).median()
    factor = (1+.5*(tab.t-2)).mean()
    return (rents(DEFAULT_K).mean()+FIXED)/(rate*factor*TICKET*MARGIN)
