This is a fuzzy fingerprinting service for llm. We want to be able to measure drift based on a specific set of instruction dataset. We will be using the openai sdk. 
1. The strict mode has a provider url, provider model, provider api key along with a set of instruct dataset. We will set the temperature to 0 for these llm calls. It will check for direct matches and generate a report. You can assume that there can be mutiple datasets it is pointing at.
2. The fuzzy mode does all the same steps, but does a semantic match (embed the result using openai embedder), a llm as a judge (Which will also be provided in the config). The key idea is to generate a report on how far its shifted. 
3. There is a dataset generation mode for a model where provided the model and a set of documents, we parse these document, make chunks using spacy and generate two distinct types of instruction summary and expand. That is basically compression and decompression. This is done in the temperature 0 mode as well. The same dataset is used to do strict or fuzzy mode fingerprinting.

This will be done using async python
