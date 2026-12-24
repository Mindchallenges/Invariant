``core/pictures``
=================

.. comp:: ``core/pictures``
   :id: COMP_CORE_PICTURES
   :part_of: SUB_ENGINE

   **Owns:** what a picture is by its bytes, and the same picture without what it tells of a
   place, a person or a camera (:need:`DEC_ADR_045_D22`, :need:`DEC_ADR_045_I10`): ``look``
   reads the first bytes, walks the file to its end and answers a ``Picture`` written anew
   from the parts that draw. EXIF, comments, previews and whatever follows the picture's end
   stay behind. PNG and JPEG come from the user, WebP too from an agent; at most 10 MB,
   12000 pixels on a side and 50 million in all. A file that breaks off, or whose parts do
   not add up, is ``PictureRefused`` with one sentence.

   **Never does:** believe a name or a type; turn a photo upright (the browser does, before
   it is sent); import anything but the standard library.
