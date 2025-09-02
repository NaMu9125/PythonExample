import tensorflow as tf
import tensorflow_datasets as tfds

imdb_sentences = []
train_data = tfds.as_numpy(tfds.load('imdb_reviews',split="train"))

for item in train_data:
    imdb_sentences.append(str(item['text']))

tokenzier = tf.keras.preprocessing.text.Tokenizer(num_words=5000)
tokenzier.fit_on_texts(imdb_sentences)
sequences = tokenzier.texts_to_sequences(imdb_sentences)

print(tokenzier.word_index)
print('--------------------------------------------------------------------------------------')
print(sequences)

test = 'string sdfgsf'
print(type(test.split(sep=' ')))

reversed_word_index = dict([(value, key) for (key, value) in tokenzier.word_index.items()])
print(reversed_word_index)

sequences = tokenzier.texts_to_sequences(["Today is a sunny day"])
print(sequences)

decode_review = ' '.join([reversed_word_index.get(i, '?') for i in sequences[0]])
print(decode_review)