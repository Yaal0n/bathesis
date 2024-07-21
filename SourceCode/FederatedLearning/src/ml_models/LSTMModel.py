import tensorflow as tf
from tensorflow.keras import layers


class LSTMModel(tf.keras.Model):
    def __init__(self, input_size, hidden_size, num_layers, output_size):
        super(LSTMModel, self).__init__()
        self.lstm_layers = [layers.LSTM(hidden_size, return_sequences=True, stateful=False) for _ in
                            range(num_layers - 1)]
        self.lstm_layers.append(layers.LSTM(hidden_size, stateful=False))
        self.dense = layers.Dense(output_size)

    def call(self, x):
        for lstm in self.lstm_layers:
            x = lstm(x)
        x = self.dense(x)
        return x
