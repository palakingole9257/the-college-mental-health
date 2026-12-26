"""Compare best-fold reporting with stricter tests. Takes several minutes."""
import numpy as np, pandas as pd, warnings
from joblib import Parallel, delayed
from sklearn.neural_network import MLPClassifier
from sklearn.model_selection import KFold
from sklearn.preprocessing import StandardScaler
warnings.filterwarnings("ignore")
df = pd.read_csv('https://raw.githubusercontent.com/roycmeghna/I-HOPE/main/Prediction/Data/df2.csv')
F = ['leisure_score','me_score','phone_score','sleep_score','social_score']

def fit(Xa, ya, Xb, yb):
    s = StandardScaler().fit(Xa); Xa, Xb = s.transform(Xa), s.transform(Xb)
    m = MLPClassifier((64,64,64), learning_rate_init=0.01, batch_size=8, random_state=42)
    acc = []
    for e in range(50):
        m.partial_fit(Xa, ya, classes=[0,1,2,3]); acc.append((m.predict(Xb) == yb).mean())
    return acc

def one(d):
    X, y = d[F].values, d['phq4_category'].astype(int).values
    last, best, maj = [], [], []
    for tr, te in KFold(5, shuffle=True, random_state=42).split(X):
        a = fit(X[tr], y[tr], X[te], y[te]); last.append(a[-1]); best.append(max(a))
        maj.append((y[te] == np.bincount(y[tr]).argmax()).mean())
    c = int(len(d) * .8)
    return (np.mean(maj), np.mean(last), max(best), fit(X[:c], y[:c], X[c:], y[c:])[-1],
            (y[c:] == np.bincount(y[:c]).argmax()).mean(), (y[1:] == y[:-1]).mean())

groups = [d for _, d in df.groupby('uid', sort=False) if len(d) >= 160]
r = np.array(Parallel(n_jobs=-1)(delayed(one)(d) for d in groups))
print(len(r), 'students')
names = ['majority (random folds)', 'network mean of folds, final epoch', 'best fold + best epoch',
         'network, time-ordered 80/20', 'majority, time-ordered', 'same label as previous row']
for n, v in zip(names, r.mean(0)):
    print(f'{n}: {v:.3f}')