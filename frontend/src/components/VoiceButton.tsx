import { useState, useRef, useEffect, useCallback } from 'react'
import { Mic, MicOff, Volume2, Loader2 } from 'lucide-react'
import { api } from '../services/api'
import toast from 'react-hot-toast'
import './VoiceButton.css'

interface VoiceButtonProps {
  className?: string
  onTranscript?: (text: string) => void
}

export default function VoiceButton({ className = '', onTranscript }: VoiceButtonProps) {
  const [isRecording, setIsRecording] = useState(false)
  const [isProcessing, setIsProcessing] = useState(false)
  const [audioLevel, setAudioLevel] = useState(0)
  const [permissionDenied, setPermissionDenied] = useState(false)

  const mediaRecorderRef = useRef<MediaRecorder | null>(null)
  const audioChunksRef = useRef<Blob[]>([])
  const audioContextRef = useRef<AudioContext | null>(null)
  const analyserRef = useRef<AnalyserNode | null>(null)
  const animationFrameRef = useRef<number | null>(null)
  const streamRef = useRef<MediaStream | null>(null)

  // Audio visualization
  const updateAudioLevel = useCallback(() => {
    if (!analyserRef.current) return

    const dataArray = new Uint8Array(analyserRef.current.frequencyBinCount)
    analyserRef.current.getByteFrequencyData(dataArray)

    // Calculate average volume
    const sum = dataArray.reduce((acc, val) => acc + val, 0)
    const average = sum / dataArray.length
    const normalized = Math.min(average / 128, 1)

    setAudioLevel(normalized)

    if (isRecording) {
      animationFrameRef.current = requestAnimationFrame(updateAudioLevel)
    }
  }, [isRecording])

  const startRecording = async () => {
    try {
      setPermissionDenied(false)

      const stream = await navigator.mediaDevices.getUserMedia({
        audio: {
          echoCancellation: true,
          noiseSuppression: true,
          autoGainControl: true,
        },
      })

      streamRef.current = stream

      // Setup audio context for visualization
      const audioContext = new (window.AudioContext || (window as any).webkitAudioContext)()
      audioContextRef.current = audioContext

      const analyser = audioContext.createAnalyser()
      analyser.fftSize = 256
      analyserRef.current = analyser

      const source = audioContext.createMediaStreamSource(stream)
      source.connect(analyser)

      // Setup media recorder
      const mediaRecorder = new MediaRecorder(stream, {
        mimeType: 'audio/webm;codecs=opus',
      })
      mediaRecorderRef.current = mediaRecorder
      audioChunksRef.current = []

      mediaRecorder.ondataavailable = (event) => {
        if (event.data.size > 0) {
          audioChunksRef.current.push(event.data)
        }
      }

      mediaRecorder.onstop = async () => {
        const audioBlob = new Blob(audioChunksRef.current, { type: 'audio/webm' })
        await sendAudioForTranscription(audioBlob)
      }

      mediaRecorder.start(100) // Collect data every 100ms
      setIsRecording(true)
      updateAudioLevel()

      toast.success('Listening...', { icon: '🎙️' })
    } catch (error) {
      if (error instanceof DOMException && error.name === 'NotAllowedError') {
        setPermissionDenied(true)
        toast.error('Microphone access denied. Please allow microphone access in your browser settings.')
      } else {
        toast.error('Failed to start recording')
      }
      console.error('Recording error:', error)
    }
  }

  const stopRecording = () => {
    if (mediaRecorderRef.current && isRecording) {
      mediaRecorderRef.current.stop()
      setIsRecording(false)

      // Stop all tracks
      if (streamRef.current) {
        streamRef.current.getTracks().forEach(track => track.stop())
        streamRef.current = null
      }

      // Close audio context
      if (audioContextRef.current) {
        audioContextRef.current.close()
        audioContextRef.current = null
      }

      if (animationFrameRef.current) {
        cancelAnimationFrame(animationFrameRef.current)
        animationFrameRef.current = null
      }

      setAudioLevel(0)
    }
  }

  const sendAudioForTranscription = async (audioBlob: Blob) => {
    setIsProcessing(true)

    try {
      const formData = new FormData()
      formData.append('file', audioBlob, 'recording.webm')

      const response = await api.post('/voice/stt', formData, {
        headers: { 'Content-Type': 'multipart/form-data' },
      })

      const transcript = response.data.text || response.data.transcript

      if (transcript) {
        onTranscript?.(transcript)
        toast.success(`Heard: "${transcript}"`, { icon: '✅' })
      }
    } catch (error) {
      console.error('Transcription error:', error)
      toast.error('Failed to transcribe audio')
    } finally {
      setIsProcessing(false)
    }
  }

  const toggleRecording = () => {
    if (isRecording || isProcessing) {
      stopRecording()
    } else {
      startRecording()
    }
  }

  // Cleanup on unmount
  useEffect(() => {
    return () => {
      stopRecording()
      if (animationFrameRef.current) {
        cancelAnimationFrame(animationFrameRef.current)
      }
    }
  }, [])

  // Keyboard shortcut (Ctrl/Cmd + Shift + Space)
  useEffect(() => {
    const handleKeyDown = (e: KeyboardEvent) => {
      if ((e.metaKey || e.ctrlKey) && e.shiftKey && e.code === 'Space') {
        e.preventDefault()
        toggleRecording()
      }
    }

    window.addEventListener('keydown', handleKeyDown)
    return () => window.removeEventListener('keydown', handleKeyDown)
  }, [isRecording, isProcessing])

  return (
    <button
      className={`voice-button ${className} ${isRecording ? 'recording' : ''} ${isProcessing ? 'processing' : ''} ${permissionDenied ? 'denied' : ''}`}
      onClick={toggleRecording}
      disabled={isProcessing}
      aria-label={isRecording ? 'Stop listening' : 'Start listening'}
      aria-pressed={isRecording}
      title={permissionDenied ? 'Microphone access denied' : isRecording ? 'Stop listening (⌘⇧Space)' : 'Start listening (⌘⇧Space)'}
    >
      <div className="voice-button-inner">
        {isProcessing ? (
          <Loader2 size={24} className="voice-icon spinning" />
        ) : isRecording ? (
          <Mic size={24} className="voice-icon recording" />
        ) : (
          <Mic size={24} className="voice-icon" />
        )}

        {/* Audio level indicator */}
        {isRecording && (
          <div className="audio-levels" aria-hidden="true">
            <span style={{ height: `${Math.max(audioLevel * 100, 5)}%` }} />
            <span style={{ height: `${Math.max(audioLevel * 80, 5)}%` }} />
            <span style={{ height: `${Math.max(audioLevel * 100, 5)}%` }} />
            <span style={{ height: `${Math.max(audioLevel * 60, 5)}%` }} />
            <span style={{ height: `${Math.max(audioLevel * 90, 5)}%` }} />
          </div>
        )}

        {/* Pulse ring when recording */}
        {isRecording && <div className="pulse-ring" aria-hidden="true" />}
      </div>

      {permissionDenied && (
        <div className="permission-tooltip">
          Click to enable microphone access in browser settings
        </div>
      )}
    </button>
  )
}