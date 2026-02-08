import React, { useState } from 'react';
import { View, Text, Button, StyleSheet } from 'react-native';

export default function Hello() {
    const [count, setCount] = useState(0);

    return (
        <View style={styles.container}>
            <Text style={styles.text}>Hello from Claris!</Text>
            <Text style={styles.text}>Count: {count}</Text>
            <Button title="Increase" onPress={() => setCount(count + 1)} />
        </View>
    );
}

const styles = StyleSheet.create({
    container: { flex: 1, justifyContent: 'center', alignItems: 'center' },
    text: { fontSize: 20, margin: 10 },
});
