#import "common.typ": thesis-title

#let layout(doc) = {
  set document(
    title: thesis-title,
    author: "Albert Jay B. Rosique",
    date: datetime.today(),
    description: "Thesis submitted in partial fulfillment of the requirements for the degree of Bachelor of Science in Computer Science",
    keywords: ("Data deduplication", "Hybrid parallel computing", "Pthreads", "MPI", "Cloud object storage"),
  )

  show text: set text(
    font: "Liberation Serif",
  )
  doc
}