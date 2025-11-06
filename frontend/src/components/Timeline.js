import React, { useState } from 'react';
import { formatDuration } from '../services/api';

const Timeline = ({ results }) => {
  const [expandedScreen, setExpandedScreen] = useState(null);

  const toggleExpanded = (screenNumber) => {
    setExpandedScreen(expandedScreen === screenNumber ? null : screenNumber);
  };

  const scrollToTop = () => {
    window.scrollTo({ top: 0, behavior: 'smooth' });
  };

  const getCombinedTranscript = (transcripts) => {
    if (!transcripts || transcripts.length === 0) {
      return 'No speech detected during this screen.';
    }
    
    return transcripts.map(t => t.text).join(' ').trim();
  };

  const getScreenDuration = (screen, nextScreen, totalDuration) => {
    if (nextScreen) {
      return nextScreen.timestamp - screen.timestamp;
    }
    
    // For last screen, calculate from last transcript or use total duration
    if (screen.transcripts && screen.transcripts.length > 0) {
      const lastTranscript = screen.transcripts[screen.transcripts.length - 1];
      return Math.max(lastTranscript.end_time - screen.timestamp, 10); // At least 10 seconds
    }
    
    return totalDuration ? totalDuration - screen.timestamp : 60; // Default 1 minute
  };

  if (!results || !results.screens || results.screens.length === 0) {
    return (
      <div className="bg-white rounded-lg shadow-md p-8 text-center">
        <svg className="h-16 w-16 text-gray-400 mx-auto mb-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
          <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M15 10l4.553-2.276A1 1 0 0121 8.618v6.764a1 1 0 01-1.447.894L15 14M5 18h8a2 2 0 002-2V8a2 2 0 00-2-2H5a2 2 0 00-2 2v8a2 2 0 002 2z" />
        </svg>
        <h3 className="text-lg font-medium text-gray-900 mb-2">No Screens Detected</h3>
        <p className="text-gray-600">No screen changes were found in this video.</p>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      {/* Results Header */}
      <div className="bg-white rounded-lg shadow-md p-6">
        <div className="flex items-center justify-between">
          <div>
            <h2 className="text-2xl font-bold text-gray-900 mb-2">Analysis Results</h2>
            <p className="text-gray-600">
              Found {results.screens.length} screen{results.screens.length !== 1 ? 's' : ''} in "{results.filename}"
            </p>
          </div>
          
          <div className="text-right">
            <div className="text-sm text-gray-500">Total Duration</div>
            <div className="text-lg font-semibold text-gray-900">
              {formatDuration(results.total_duration)}
            </div>
          </div>
        </div>
      </div>

      {/* Timeline Grid */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
        {results.screens.map((screen, index) => {
          const nextScreen = results.screens[index + 1];
          const duration = getScreenDuration(screen, nextScreen, results.total_duration);
          const combinedTranscript = getCombinedTranscript(screen.transcripts);
          const isExpanded = expandedScreen === screen.screen_number;
          
          return (
            <div
              key={screen.screen_number}
              className="bg-white rounded-lg shadow-md hover:shadow-lg transition-shadow duration-200"
            >
              {/* Screenshot */}
              <div className="relative">
                <img
                  src={`http://127.0.0.1:8000/${screen.screenshot_path}`}
                  alt={`Screen ${screen.screen_number}`}
                  className="w-full h-48 object-cover rounded-t-lg"
                  onError={(e) => {
                    e.target.src = 'data:image/svg+xml;base64,PHN2ZyB3aWR0aD0iMzIwIiBoZWlnaHQ9IjE4MCIgdmlld0JveD0iMCAwIDMyMCAxODAiIGZpbGw9Im5vbmUiIHhtbG5zPSJodHRwOi8vd3d3LnczLm9yZy8yMDAwL3N2ZyI+CjxyZWN0IHdpZHRoPSIzMjAiIGhlaWdodD0iMTgwIiBmaWxsPSIjRjNGNEY2Ii8+CjxwYXRoIGQ9Ik0xNDQgNzJIMTc2VjEwNEgxNDRWNzJaIiBmaWxsPSIjOUI5QkEwIi8+CjxwYXRoIGQ9Ik0xNTIgODBIMTY4Vjk2SDE1MlY4MFoiIGZpbGw9IiNGM0Y0RjYiLz4KPC9zdmc+';
                  }}
                />
                
                {/* Screen Number Badge */}
                <div className="absolute top-2 left-2 bg-black bg-opacity-75 text-white px-2 py-1 rounded text-sm font-medium">
                  Screen {screen.screen_number}
                </div>
                
                {/* Timestamp Badge */}
                <div className="absolute top-2 right-2 bg-black bg-opacity-75 text-white px-2 py-1 rounded text-sm">
                  {formatDuration(screen.timestamp)}
                </div>
              </div>

              {/* Content */}
              <div className="p-4">
                {/* Duration */}
                <div className="flex items-center justify-between mb-3">
                  <span className="text-sm text-gray-500">Duration</span>
                  <span className="text-sm font-medium text-gray-900">
                    {formatDuration(duration)}
                  </span>
                </div>

                {/* Transcript Preview */}
                <div className="mb-4">
                  <h4 className="text-sm font-medium text-gray-900 mb-2">Transcript</h4>
                  <div className="text-sm text-gray-700 leading-relaxed">
                    {isExpanded ? (
                      <div className="space-y-2">
                        {screen.transcripts && screen.transcripts.length > 0 ? (
                          screen.transcripts.map((transcript, idx) => (
                            <div key={idx} className="border-l-2 border-gray-200 pl-3">
                              <div className="text-xs text-gray-500 mb-1">
                                {formatDuration(transcript.start_time)} - {formatDuration(transcript.end_time)}
                              </div>
                              <div>{transcript.text}</div>
                            </div>
                          ))
                        ) : (
                          <div className="text-gray-500 italic">No speech detected during this screen.</div>
                        )}
                      </div>
                    ) : (
                      <div className="line-clamp-3">
                        {combinedTranscript.length > 150
                          ? `${combinedTranscript.substring(0, 150)}...`
                          : combinedTranscript
                        }
                      </div>
                    )}
                  </div>
                </div>

                {/* Expand/Collapse Button */}
                {screen.transcripts && screen.transcripts.length > 0 && (
                  <button
                    onClick={() => toggleExpanded(screen.screen_number)}
                    className="w-full text-sm text-primary-600 hover:text-primary-700 font-medium transition-colors"
                  >
                    {isExpanded ? 'Show Less' : 'Show Full Transcript'}
                  </button>
                )}
              </div>
            </div>
          );
        })}
      </div>

      {/* Scroll to Top Button */}
      {results.screens.length > 6 && (
        <div className="text-center">
          <button
            onClick={scrollToTop}
            className="inline-flex items-center px-4 py-2 border border-gray-300 text-sm font-medium rounded-lg text-gray-700 bg-white hover:bg-gray-50 transition-colors"
          >
            <svg className="h-4 w-4 mr-2" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M5 10l7-7m0 0l7 7m-7-7v18" />
            </svg>
            Back to Top
          </button>
        </div>
      )}
    </div>
  );
};

export default Timeline;
