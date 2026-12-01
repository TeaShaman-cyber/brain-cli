import Lean

namespace CacheState

-- An abstract cache of key/value pairs. A commit must be atomic at this level.
abbrev Cache := Nat → Option Nat

def put (c : Cache) (key value : Nat) : Cache :=
  fun k => if k = key then some value else c k

theorem put_own (c : Cache) (k v : Nat) : put c k v k = some v := by
  simp [put]

theorem put_preserves_other (c : Cache) (k v q : Nat) (h : q ≠ k) :
    put c k v q = c q := by
  simp [put, h]

theorem distinct_commute (c : Cache) (a b va vb : Nat) (h : a ≠ b) :
    put (put c a va) b vb = put (put c b vb) a va := by
  funext k
  by_cases ha : k = a
  · subst k
    simp [put, h]
  · by_cases hb : k = b
    · subst k
      simp [put, ha]
    · simp [put, ha, hb]

def applyWrites (c : Cache) (ws : List (Nat × Nat)) : Cache :=
  ws.foldl (fun acc w => put acc w.1 w.2) c

-- Any number of later commits for other keys preserves the observed value.
theorem preserves_across_writes (c : Cache) (q : Nat) (ws : List (Nat × Nat))
    (h : ∀ w ∈ ws, q ≠ w.1) : applyWrites c ws q = c q := by
  induction ws generalizing c with
  | nil => rfl
  | cons w rest ih =>
    change applyWrites (put c w.1 w.2) rest q = c q
    rw [ih (put c w.1 w.2) (fun w' hw' => h w' (by simp [hw']))]
    exact put_preserves_other c w.1 w.2 q (h w (by simp))

theorem committed_value_survives (c : Cache) (q v : Nat) (ws : List (Nat × Nat))
    (h : ∀ w ∈ ws, q ≠ w.1) :
    applyWrites (put c q v) ws q = some v := by
  rw [preserves_across_writes (put c q v) q ws h, put_own]

-- Stale whole-cache replacement: the second writer uses an old snapshot.
theorem stale_replacement_loses (c : Cache) (a b va vb : Nat)
    (h : a ≠ b) (emptyA : c a = none) :
    put c b vb a = none ∧ put (put c a va) b vb a = some va := by
  constructor
  · rw [put_preserves_other c b vb a h, emptyA]
  · rw [put_preserves_other (put c a va) b vb a h, put_own]

-- Finite independent model for the exact prior Python/Wolfram experiment.
-- Each process performs read, fetch, commit in order. All writes succeed.
structure State where
  stale : Nat := 0
  merged : Nat := 0
  snapA : Nat := 0
  snapB : Nat := 0
  countA : Nat := 0
  countB : Nat := 0
  deriving Repr, DecidableEq

def step (s : State) (a : Bool) : State :=
  if a then
    match s.countA with
    | 0 => {s with snapA := s.stale, countA := 1}
    | 1 => {s with countA := 2}
    | 2 => {s with stale := s.snapA ||| 1, merged := s.merged ||| 1, countA := 3}
    | _ => s
  else
    match s.countB with
    | 0 => {s with snapB := s.stale, countB := 1}
    | 1 => {s with countB := 2}
    | 2 => {s with stale := s.snapB ||| 2, merged := s.merged ||| 2, countB := 3}
    | _ => s

def words : Nat → List (List Bool)
  | 0 => [[]]
  | n+1 => (words n).map (true :: ·) ++ (words n).map (false :: ·)

theorem mem_words (n : Nat) (w : List Bool) :
    w ∈ words n ↔ w.length = n := by
  induction n generalizing w with
  | zero => simp [words]
  | succ n ih =>
    cases w with
    | nil => simp [words]
    | cons a rest =>
      cases a <;> simp [words, ih]

def legal : List (List Bool) :=
  (words 6).filter (fun w => w.count true == 3)

theorem legal_complete (w : List Bool) :
    w ∈ legal ↔ w.length = 6 ∧ w.count true = 3 := by
  simp [legal, mem_words]

def run (w : List Bool) : State := w.foldl step {}

def label (w : List Bool) : String :=
  String.ofList (w.map (fun a => if a then 'A' else 'B'))

def rows : List (String × Nat × Nat) :=
  legal.map (fun w => (label w, (run w).stale, (run w).merged))

theorem schedule_count : legal.length = 20 := by decide
theorem stale_lost_count : (rows.filter (fun r => r.2.1 != 3)).length = 18 := by decide
theorem merge_all_schedules : rows.all (fun r => r.2.2 == 3) = true := by decide
theorem barrier_counterexample :
    (run [true,false,true,false,true,false]).stale = 2 := by decide
theorem sequential_control :
    (run [true,true,true,false,false,false]).stale = 3 := by decide

#print axioms distinct_commute
#print axioms committed_value_survives
#print axioms stale_replacement_loses
#print axioms legal_complete
#print axioms schedule_count
#print axioms stale_lost_count
#print axioms merge_all_schedules
#print axioms barrier_counterexample
#print axioms sequential_control

end CacheState

def main : IO Unit := do
  for (schedule, stale, merged) in CacheState.rows do
    IO.println s!"ROW {schedule} {stale} {merged}"
