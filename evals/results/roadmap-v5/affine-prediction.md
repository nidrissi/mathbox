# An obstruction to choosing a common origin

**Model ID:** unknown

This is a new development family for the [bounded request](../../fixtures/affine-fixed.md).
I fixed the proposed invariant, proof and additional test below before
running an enumerator. This is an exposed derivation. No claim about
model training, independent discovery or historical priority is intended.

## Derive the missing condition

Write $s(v)=Av+c$ and $t(v)=Bv+d$. Individual fixed points place $c$ in
the image of $I-A$ and $d$ in the image of $I-B$. Choosing an origin $w$
subtracts $((I-A)w,(I-B)w)$ from the pair $(c,d)$. Thus the remaining
obstruction is the class of $(c,d)$ in

$$
(V\oplus V)/\{((I-A)w,(I-B)w):w\in V\}.
$$

Zero is necessary and sufficient. A preimage fixes both generators,
hence every word. A basis change acts on both components and conjugates
the two linear parts, inducing an isomorphism of quotients. The vanishing
test is invariant. A raw first coordinate of the defect fails even
under interchanging two basis vectors.

## A separation on sixteen points

Take $x,y\in\mathbb F_2^2$ and let $M(x_1,x_2)=(x_2,x_1+x_2)$.
Use

$$
s(x,y)=(x,y+x),\qquad t_b(x,y)=(x,y+Mx+b).
$$

The generators commute and square to the identity. Compare $b=0$ and
$b=(1,0)$. The linear parts are identical. A nonidentity word with
exponents $(a,e)$ fixes precisely the points where
$(aI+eM)x=eb$. Each of $I,M,I+M$ has determinant one, so each word
has four fixed points, with $y$ arbitrary. Yet $s$ forces $x=0$ and
then $t_b$ fixes the point exactly when $b=0$. The old data agree and
the two vanishing tests differ. Furthermore, division by $|G|=4$
is unavailable in this field.

## Prospective test

Keep the same criterion and change the prime and dimension. I predict
that individual fixed points cease to suffice in dimension three over
$\mathbb F_3$, while they do suffice over $\mathbb F_2$ in dimension
three. Test the following cells before accepting any new implication.

| Coefficients and group | What can already be checked |
|---|---|
| Any field, cyclic action | A fixed point of a generator works for the group. |
| Field with $p$ invertible, $C_p^2$ | The affine average of the orbit of any point is fixed. Its coefficients sum to one. |
| $\mathbb F_p$, $C_p^2$, dimension one | A linear image of order dividing both $p^2$ and $p-1$ is trivial. Every pure translation having a fixed point is trivial too. |
| $\mathbb F_p$, $C_p^2$, dimension two | The affine image injects into the linear image by the same translation test. The order $(p^2-1)(p^2-p)$ of the linear group contains only one factor of $p$. The image is cyclic. |
| $\mathbb F_2$, $C_2^2$, dimension four | The displayed pair separates the cases. |

In dimension three the divisibility argument no longer forces a cyclic
image. Enumerate all commuting linear parts of order dividing $p$ in
the two dimension-three cells. By choosing a fixed point for $s$,
normalize $c=0$. For every possible $d$, check the group relations and
the fixed points of **all** words. Compare the obstruction with a direct
count of simultaneous fixed points. With $A,B$ unchanged, the zero-shift
action is the control. For any affine map with a fixed point its fixed
set is a translate of the linear fixed space. Thus every admissible
nonzero obstruction already gives a separating pair. A positive or
negative computation in one cell concerns that cell only.
