/**
 * Page for creating a new purchase.
 */
import { useState } from 'react';
import { useMutation } from '@apollo/client';
import { CREATE_PURCHASE } from '../graphql/mutations';
import { GET_DASHBOARD, GET_PURCHASES } from '../graphql/queries';
import { useNavigate } from 'react-router-dom';
import ErrorMessage from '../components/common/ErrorMessage';

// For demo purposes, using user ID 1
const USER_ID = 1;

function CreatePurchasePage() {
  const navigate = useNavigate();
  const [description, setDescription] = useState('');
  const [totalAmount, setTotalAmount] = useState('');
  const [installmentCount, setInstallmentCount] = useState('');

  const [createPurchase, { loading, error }] = useMutation(CREATE_PURCHASE, {
    refetchQueries: [
      { query: GET_DASHBOARD, variables: { userId: USER_ID } },
      { query: GET_PURCHASES, variables: { userId: USER_ID } },
    ],
    onCompleted: () => {
      navigate('/');
    },
  });

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();

    if (!description || !totalAmount || !installmentCount) {
      return;
    }

    try {
      await createPurchase({
        variables: {
          input: {
            userId: USER_ID,
            description,
            totalAmount: parseFloat(totalAmount),
            installmentCount: parseInt(installmentCount, 10),
          },
        },
      });
    } catch (err) {
      // Error handled by error state
      console.error('Error creating purchase:', err);
    }
  };

  return (
    <div className="px-4 py-6 sm:px-0">
      <div className="mb-8">
        <h2 className="text-3xl font-bold text-gray-900">Create Purchase</h2>
        <p className="mt-2 text-sm text-gray-600">
          Create a new purchase and split it into installments
        </p>
      </div>

      <div className="bg-white shadow rounded-lg">
        <div className="px-4 py-5 sm:p-6">
          {error && <ErrorMessage error={error} />}

          <form onSubmit={handleSubmit} className="space-y-6">
            <div>
              <label
                htmlFor="description"
                className="block text-sm font-medium text-gray-700"
              >
                Description
              </label>
              <div className="mt-1">
                <input
                  type="text"
                  id="description"
                  value={description}
                  onChange={(e) => setDescription(e.target.value)}
                  required
                  className="shadow-sm focus:ring-indigo-500 focus:border-indigo-500 block w-full sm:text-sm border-gray-300 rounded-md"
                  placeholder="e.g., Laptop, Furniture, etc."
                />
              </div>
            </div>

            <div>
              <label
                htmlFor="totalAmount"
                className="block text-sm font-medium text-gray-700"
              >
                Total Amount ($)
              </label>
              <div className="mt-1">
                <input
                  type="number"
                  id="totalAmount"
                  value={totalAmount}
                  onChange={(e) => setTotalAmount(e.target.value)}
                  required
                  min="0.01"
                  step="0.01"
                  className="shadow-sm focus:ring-indigo-500 focus:border-indigo-500 block w-full sm:text-sm border-gray-300 rounded-md"
                  placeholder="0.00"
                />
              </div>
            </div>

            <div>
              <label
                htmlFor="installmentCount"
                className="block text-sm font-medium text-gray-700"
              >
                Number of Installments
              </label>
              <div className="mt-1">
                <input
                  type="number"
                  id="installmentCount"
                  value={installmentCount}
                  onChange={(e) => setInstallmentCount(e.target.value)}
                  required
                  min="1"
                  className="shadow-sm focus:ring-indigo-500 focus:border-indigo-500 block w-full sm:text-sm border-gray-300 rounded-md"
                  placeholder="e.g., 6"
                />
              </div>
              <p className="mt-2 text-sm text-gray-500">
                The purchase will be split into equal installments
              </p>
            </div>

            <div className="flex justify-end">
              <button
                type="button"
                onClick={() => navigate('/')}
                className="bg-white py-2 px-4 border border-gray-300 rounded-md shadow-sm text-sm font-medium text-gray-700 hover:bg-gray-50 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-indigo-500"
              >
                Cancel
              </button>
              <button
                type="submit"
                disabled={loading}
                className="ml-3 inline-flex justify-center py-2 px-4 border border-transparent shadow-sm text-sm font-medium rounded-md text-white bg-indigo-600 hover:bg-indigo-700 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-indigo-500 disabled:opacity-50"
              >
                {loading ? 'Creating...' : 'Create Purchase'}
              </button>
            </div>
          </form>
        </div>
      </div>
    </div>
  );
}

export default CreatePurchasePage;

