import React, { useState, useEffect } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { apiService } from '../services/api';
import Timeline from './Timeline';

const StatusPage = () => {
  const { jobId } = useParams();
  const navigate = useNavigate();
  
  const [jobStatus, setJobStatus] = useState(null);
  const [results, setResults] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [pollingInterval, setPollingInterval] = useState(null);

  const fetchJobStatus = async () => {
    try {
      const status = await apiService.getJobStatus(jobId);
      setJobStatus(status);
      
      if (status.status === 'completed') {
        // Fetch results when completed
        const jobResults = await apiService.getJobResults(jobId);
        setResults(jobResults);
        
        // Stop polling
        if (pollingInterval) {
          clearInterval(pollingInterval);
          setPollingInterval(null);
        }
      } else if (status.status === 'failed') {
        // Stop polling on failure
        if (pollingInterval) {
          clearInterval(pollingInterval);
          setPollingInterval(null);
        }
      }
      
      setLoading(false);
      setError(null);
      
    } catch (err) {
      console.error('Error fetching job status:', err);
      setError(err.response?.data?.detail || 'Failed to fetch job status');
      setLoading(false);
      
      // Stop polling on error
      if (pollingInterval) {
        clearInterval(pollingInterval);
        setPollingInterval(null);
      }
    }
  };

  useEffect(() => {
    if (!jobId) {
      navigate('/');
      return;
    }

    // Initial fetch
    fetchJobStatus();

    // Set up polling for non-completed jobs
    const interval = setInterval(() => {
      fetchJobStatus();
    }, 2000); // Poll every 2 seconds

    setPollingInterval(interval);

    // Cleanup on unmount
    return () => {
      if (interval) {
        clearInterval(interval);
      }
    };
  }, [jobId, navigate]); // eslint-disable-line react-hooks/exhaustive-deps

  const handleDeleteJob = async () => {
    if (!window.confirm('Are you sure you want to delete this job? This action cannot be undone.')) {
      return;
    }

    try {
      await apiService.deleteJob(jobId);
      navigate('/');
    } catch (err) {
      console.error('Error deleting job:', err);
      setError(err.response?.data?.detail || 'Failed to delete job');
    }
  };

  const handleStartNew = () => {
    navigate('/');
  };

  const getStatusIcon = (status) => {
    switch (status) {
      case 'queued':
        return (
          <svg className="animate-spin h-6 w-6 text-blue-600" fill="none" viewBox="0 0 24 24">
            <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" />
            <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z" />
          </svg>
        );
      case 'processing':
        return (
          <svg className="animate-spin h-6 w-6 text-blue-600" fill="none" viewBox="0 0 24 24">
            <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" />
            <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z" />
          </svg>
        );
      case 'completed':
        return (
          <svg className="h-6 w-6 text-green-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M5 13l4 4L19 7" />
          </svg>
        );
      case 'failed':
        return (
          <svg className="h-6 w-6 text-red-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" />
          </svg>
        );
      default:
        return null;
    }
  };

  const getStatusMessage = (status, progress) => {
    switch (status) {
      case 'queued':
        return 'Your video is in the queue and will be processed shortly...';
      case 'processing':
        if (progress < 30) return 'Analyzing video frames...';
        if (progress < 60) return 'Detecting screen changes...';
        if (progress < 80) return 'Transcribing audio...';
        return 'Synchronizing results...';
      case 'completed':
        return 'Analysis completed successfully!';
      case 'failed':
        return 'Analysis failed. Please try again.';
      default:
        return 'Unknown status';
    }
  };

  if (loading && !jobStatus) {
    return (
      <div className="min-h-screen bg-gray-50 flex items-center justify-center">
        <div className="text-center">
          <svg className="animate-spin h-8 w-8 text-blue-600 mx-auto mb-4" fill="none" viewBox="0 0 24 24">
            <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" />
            <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z" />
          </svg>
          <p className="text-gray-600">Loading job status...</p>
        </div>
      </div>
    );
  }

  if (error) {
    return (
      <div className="min-h-screen bg-gray-50 py-8">
        <div className="max-w-4xl mx-auto px-6">
          <div className="bg-white rounded-lg shadow-md p-8 text-center">
            <svg className="h-16 w-16 text-red-400 mx-auto mb-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 8v4m0 4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z" />
            </svg>
            <h2 className="text-2xl font-bold text-gray-900 mb-2">Error</h2>
            <p className="text-gray-600 mb-6">{error}</p>
            <button
              onClick={handleStartNew}
              className="inline-flex items-center px-6 py-3 border border-transparent text-base font-medium rounded-lg text-white bg-primary-600 hover:bg-primary-700 transition-colors"
            >
              Start New Analysis
            </button>
          </div>
        </div>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-gray-50 py-8">
      <div className="max-w-6xl mx-auto px-6">
        {/* Header */}
        <div className="text-center mb-8">
          <h1 className="text-3xl font-bold text-gray-900 mb-2">
            Video Analysis
          </h1>
          <p className="text-lg text-gray-700">
            Job ID: {jobId}
          </p>
        </div>

        {/* Status Card */}
        <div className="bg-white rounded-lg shadow-md p-8 mb-8">
          <div className="flex items-center justify-center mb-6">
            {getStatusIcon(jobStatus?.status)}
            <h2 className="text-2xl font-bold text-gray-900 ml-3">
              {jobStatus?.status?.charAt(0).toUpperCase() + jobStatus?.status?.slice(1)}
            </h2>
          </div>

          <p className="text-center text-gray-600 mb-6">
            {getStatusMessage(jobStatus?.status, jobStatus?.progress)}
          </p>

          {/* Progress Bar */}
          {jobStatus?.status === 'processing' && (
            <div className="mb-6">
              <div className="flex justify-between text-sm mb-2">
                <span className="text-gray-600">Progress</span>
                <span className="text-gray-900 font-medium">{jobStatus.progress}%</span>
              </div>
              <div className="w-full bg-gray-200 rounded-full h-3">
                <div
                  className="bg-blue-600 h-3 rounded-full transition-all duration-500"
                  style={{ width: `${jobStatus.progress}%` }}
                />
              </div>
            </div>
          )}

          {/* Error Message */}
          {jobStatus?.status === 'failed' && jobStatus?.error && (
            <div className="mb-6 p-4 bg-red-50 border border-red-200 rounded-lg">
              <p className="text-red-700 text-sm">{jobStatus.error}</p>
            </div>
          )}

          {/* Action Buttons */}
          <div className="flex justify-center space-x-4">
            {jobStatus?.status === 'completed' && (
              <button
                onClick={handleStartNew}
                className="inline-flex items-center px-6 py-3 border border-gray-300 text-base font-medium rounded-lg text-gray-700 bg-white hover:bg-gray-50 transition-colors"
              >
                Analyze Another Video
              </button>
            )}
            
            <button
              onClick={handleDeleteJob}
              className="inline-flex items-center px-6 py-3 border border-transparent text-base font-medium rounded-lg text-white bg-red-600 hover:bg-red-700 transition-colors"
            >
              Delete Job
            </button>
          </div>
        </div>

        {/* Results Timeline */}
        {results && jobStatus?.status === 'completed' && (
          <Timeline results={results} />
        )}
      </div>
    </div>
  );
};

export default StatusPage;
