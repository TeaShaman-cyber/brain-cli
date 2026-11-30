-- Abstract protocol model; transport and malformed-event handling are out of scope.
inductive Outcome where
  | complete | emptyError | incompleteError | incompleteAllowed
  deriving DecidableEq, Repr

def classify (content reasoning finish allow : Bool) : Outcome :=
  if finish then .complete
  else if content || reasoning then
    if allow then .incompleteAllowed else .incompleteError
  else .emptyError

def classifyWire (content reasoning finish allow _usage _done : Bool) : Outcome :=
  classify content reasoning finish allow

theorem finish_sufficient (c r a u d : Bool) :
    classifyWire c r true a u d = .complete := by
  rfl

theorem strict_partial_rejected (c r u d : Bool) (h : c || r = true) :
    classifyWire c r false false u d = .incompleteError := by
  cases c <;> cases r <;> simp_all [classifyWire, classify]

theorem markers_irrelevant (c r f a u d u' d' : Bool) :
    classifyWire c r f a u d = classifyWire c r f a u' d' := by
  rfl

theorem opt_out_not_complete (c r u d : Bool) (h : c || r = true) :
    classifyWire c r false true u d = .incompleteAllowed := by
  cases c <;> cases r <;> simp_all [classifyWire, classify]
