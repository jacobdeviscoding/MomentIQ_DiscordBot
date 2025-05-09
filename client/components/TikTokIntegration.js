import React, { useState, useEffect } from 'react';
import axios from 'axios';

const API_BASE_URL = process.env.REACT_APP_API_URL || 'http://localhost:8000';

const TikTokIntegration = ({ userId }) => {
  const [isConnected, setIsConnected] = useState(false);
  const [productLink, setProductLink] = useState('');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);
  const [success, setSuccess] = useState(null);

  // Check if user has connected TikTok account
  useEffect(() => {
    const checkConnection = async () => {
      try {
        const response = await axios.get(`${API_BASE_URL}/tiktok/status?userId=${userId}`);
        setIsConnected(response.data.connected);
      } catch (err) {
        console.error('Error checking TikTok connection:', err);
        setIsConnected(false);
      }
    };

    if (userId) {
      checkConnection();
    }
  }, [userId]);

  // Connect TikTok account
  const connectTikTok = () => {
    window.location.href = `${API_BASE_URL}/tiktok/auth?userId=${userId}`;
  };

  // Add product to showcase
  const addProduct = async (e) => {
    e.preventDefault();
    setLoading(true);
    setError(null);
    setSuccess(null);

    try {
      const response = await axios.post(`${API_BASE_URL}/tiktok/api/showcase/add`, {
        userId,
        productLink
      });

      setSuccess('Product added to showcase successfully!');
      setProductLink('');
    } catch (err) {
      setError(err.response?.data?.error || 'Failed to add product');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="tiktok-integration">
      <h2>TikTok Shop Integration</h2>
      
      {!isConnected ? (
        <div>
          <p>Connect your TikTok Shop account to showcase products</p>
          <button onClick={connectTikTok}>Connect TikTok Shop</button>
        </div>
      ) : (
        <div>
          <p className="success">✅ TikTok Shop Connected</p>
          
          <form onSubmit={addProduct}>
            <h3>Add Product to Showcase</h3>
            <div>
              <label htmlFor="productLink">Product Link:</label>
              <input
                type="text"
                id="productLink"
                value={productLink}
                onChange={(e) => setProductLink(e.target.value)}
                placeholder="https://www.example.com/api/v1/share/AImHx6DlXqP1"
                required
              />
            </div>
            
            <button type="submit" disabled={loading}>
              {loading ? 'Adding...' : 'Add Product'}
            </button>
            
            {error && <p className="error">{error}</p>}
            {success && <p className="success">{success}</p>}
          </form>
        </div>
      )}
    </div>
  );
};

export default TikTokIntegration;