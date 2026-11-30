#set page(numbering: "1")
#heading("CHAPTER 6", numbering: "1", supplement: "Chapter") <6.0>

#counter(heading).update(6)
#set heading(depth: 2, numbering: "1.")

#import "../../config/common.typ": datatable

// A table caption sits above its table (config/format.typ); keep the two on one
// page so a break never separates a numbered title from the rows it introduces.
#show figure.where(kind: table): it => block(breakable: false, it)

#include "6.1.typ"
#include "6.2.typ"
#include "6.3.typ"
#include "6.4.typ"
#include "6.5.typ"
#include "6.6.typ"
#include "6.7.typ"
#include "6.8.typ"
#include "6.9.typ"
#include "6.10.typ"
#include "6.11.typ"
