# When individual fixed points suffice

**Model ID:** unknown

The [initial return](affine-prediction.md) settles the
[requested bounded question](../../fixtures/affine-fixed.md).
I froze it in `bbe08a5` before writing or running the enumeration.
Here are the additional tests and subsequent proof. I knew the first
construction and both predictions. This is a development exercise on a
different family from the diagram and averaging cases.

## Finite checks

Run `python3 -B evals/roadmap/affine.py`. Counts refer to ordered
generators on a fixed space. Isomorphic actions can occur many times.

| Dimension three | $p=2$ | $p=3$ |
|---|---:|---:|
| Matrices tried | 512 | 19,683 |
| Matrices with $p$th power the identity | 22 | 729 |
| Commuting linear pairs | 148 | 9,153 |
| Normalized actions with each generator fixing a point | 274 | 37,233 |
| Of these, every word fixes some point | 211 | 33,073 |
| Of these, no simultaneous fixed point | 0 | 14,976 |

Choosing a fixed point of $s$ as origin leaves $s(x)=Ax$ and
$t(x)=Bx+d$. Then $d$ must lie in $\ker(I-A)\cap\operatorname{im}(I-B)$.
Conversely these conditions give commutation and a fixed point of $t$.
Conjugating $t$ by a translation shows $t^p=1$. Thus the enumeration
covers every action up to a change of origin. For each candidate I
compared elimination on the two simultaneous equations with direct
intersection of fixed sets. For each exception I also checked every word
against the action with $d=0$. No count disagreed. The script prints the
first witness in lexicographic search order, using row arrays acting on
column vectors and ordering the words $s^a t^e$ with $e$ varying fastest.

As a second construction, try all $8!$ permutations $g$ of the binary
space and check additivity of $g(x)-g(0)$ by XOR. Among these, 43 square
to the identity and fix a point. Of their ordered pairs, 379 commute and
have a product fixing a point. All have a common fixed point and 211 have
$s(0)=0$. In dimension four the two actions in the initial return give
fixed counts $(4,4,4)$ for the three nonidentity elements, and 4 versus
0 common fixed points.

## Odd primes

For any odd prime take $V=\mathbb F_p^3$ with basis $e_1,e_2,e_3$.
Let $N$ carry $e_3$ to $e_2$, $e_2$ to $e_1$, and $e_1$ to zero. Set

$$
s(x)=(I+N)x,\qquad
t_b(x)=(I+N^2)x+b e_1,\qquad b\in\{0,1\}.
$$

The linear parts commute and $s$ fixes $e_1$, so these affine maps
commute. Their $p$th powers are the identity since $N^p=0$ and the
translation vector of $t_b$ is fixed by its linear part. If $a\ne0$
in the field, $s^a t_b^e$ fixes $-(eb/a)e_2$ by direct substitution.
For $a=0$, $-b e_3$ works. Thus both actions meet the hypotheses.
Their linear parts agree and every affine fixed set is a translate of
the corresponding linear fixed space. The individual counts agree.
But $s$ fixes precisely the multiples of $e_1$, and $t_b$ translates
this line by $b e_1$. Only $b=0$ gives a common point.

This argument works uniformly. I also checked the indicated points and
the two profiles directly at $p=3,5,7,11$ as a check on the formulas.

## The binary obstruction needs a fourth dimension

In dimension three over $\mathbb F_2$, each linear part differs from
the identity by a square-zero operator, whose image is contained in its
kernel. Its rank is at most one. A generator with identity linear part
and a fixed point is trivial, so suppose both ranks are one. Write

$$
s(x)=x+(\phi(x)+a)u,\qquad
t(x)=x+(\psi(x)+b)v.
$$

Here $\phi,\psi$ are nonzero linear forms, $u,v$ nonzero vectors,
$\phi(u)=\psi(v)=0$, and the translation terms have the displayed
form because each generator fixes a point. Independent forms give a
solution to $\phi(x)=a,\ \psi(x)=b$. Otherwise $\phi=\psi$. A fixed
point of $st$ then satisfies

$$
(u+v)\phi(x)=a u+b v.
$$

If $u=v$, this forces $a=b$. If they differ, they are independent and
the two coefficients again agree. Any $x$ with $\phi(x)=a$ now works
for both generators.

Together with the dimension-one and dimension-two arguments in the
initial return, this gives minimum dimension four for $p=2$ and three
for each odd $p$. This concerns affine actions of $C_p^2$ over
$\mathbb F_p$ with every element fixing a point. No priority claim or
conclusion about other groups is involved.
