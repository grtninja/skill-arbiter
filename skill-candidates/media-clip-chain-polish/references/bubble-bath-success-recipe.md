# Bubble Bath success recipe

The accepted Bubble Bath process produced a roughly 1:39 polished clip by rebuilding generated snippets into a recipe-driven chain instead of waiting for one monolithic generation.

Key ingredients:

- exact source frame ranges from generated clips;
- forward/reverse legs only where motion reads naturally;
- blink/breath holds between legs;
- duplicate-frame slowdowns for segments that played too fast;
- true 60fps conform after frame duplication;
- exact UHD final target `2160x3840` for vertical full-UHD;
- final polish after the chain timing was accepted;
- optional audio added as separate stems after visual acceptance.

Failure modes found:

- visible frame skip around segment joins when the wrong start keyframe was used;
- turnback segment too long before a rear/showoff continuation;
- showoff segment too fast until frames were duplicated;
- contact cards alone were insufficient to see the skip;
- empty standby/status loops blocked operator input.

Repeatable fix:

1. Build a recipe.
2. Generate the review MP4.
3. Inspect the exact problem seconds.
4. Adjust frame ranges or duplicate factors.
5. Rebuild from the same recipe.
6. Upscale only after timing passes.
