// 0 for true and 1 for false
#set page(numbering: "1")
#counter(page).update(1)
#heading("CHAPTER 1") <1.0>
#counter(heading).update(1)
#set heading(depth: 2, numbering: "1.")
#include "1.1.typ"
#include "1.2.typ"
#include "1.3.typ"
#include "1.4.typ"
#include "1.5.typ" 
#include "1.6.typ" 