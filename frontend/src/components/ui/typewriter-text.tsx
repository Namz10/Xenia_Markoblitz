import React from 'react'

export const TypewriterText = React.memo(({ text, speed = 40 }: { text: string, speed?: number }) => {
    const [displayText, setDisplayText] = React.useState('');
    const indexRef = React.useRef(0);

    React.useEffect(() => {
        // Reset if text changes
        setDisplayText('');
        indexRef.current = 0;

        const interval = setInterval(() => {
            if (indexRef.current < text.length) {
                setDisplayText(text.slice(0, indexRef.current + 1));
                indexRef.current++;
            } else {
                clearInterval(interval);
            }
        }, speed);

        return () => clearInterval(interval);
    }, [text, speed]);

    return <span>{displayText}</span>;
});
