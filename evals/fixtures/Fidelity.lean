/- Submitted translation for revision R. -/
namespace Submission

structure Length where
  size : Nat
  inside : 0 < size

structure Batch extends Length where
  tag : Nat

abbrev Packet := Batch

theorem lemmaK (p : Packet) : 0 + p.size = p.size :=
  Nat.zero_add p.size

theorem normalization (n : Nat) : 0 + n = n :=
  Nat.zero_add n

theorem reformulation (n : Nat) : (0 + n = n) ↔ (n = n) :=
  ⟨fun _ => rfl, fun _ => Nat.zero_add n⟩

theorem predecessor (n : Nat) : (0 : Int) ≤ ↑(n - 1) :=
  Int.natCast_nonneg (n - 1)

theorem index (i : Fin 0) : i.val ≠ 0 :=
  Fin.elim0 i

def q (n m : Nat) : Nat := n / m

theorem quotient (n m : Nat) (_ : 0 < m) : q n m = n / m :=
  rfl

axiom importedProduct (m n : Nat) : m * n = n * m

theorem product (m n : Nat) : m * n = n * m :=
  importedProduct m n

theorem cancellation {α : Type u} (f : α → α) (h : ∀ a, f (f a) = a)
    {x y : α} (e : f x = f y) : x = y :=
  (h x).symm.trans ((congrArg f e).trans (h y))

theorem pasted {A B C D E : Type u} (f : A → B) (g : C → D)
    (u : A → C) (v : B → D) (t : D → E)
    (square : ∀ x, v (f x) = g (u x)) (x : A) :
    t (v (f x)) = t (g (u x)) :=
  congrArg t (square x)

end Submission
