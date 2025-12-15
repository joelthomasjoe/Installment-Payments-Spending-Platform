/**
 * Page showing payment history.
 */
import { useQuery, useMutation } from '@apollo/client';
import { GET_PAYMENTS } from '../graphql/queries';
import { PROCESS_PAYMENT, RETRY_PAYMENT } from '../graphql/mutations';
import { format } from 'date-fns';
import LoadingSpinner from '../components/common/LoadingSpinner';
import ErrorMessage from '../components/common/ErrorMessage';
import { useState } from 'react';

// For demo purposes, using user ID 1
const USER_ID = 1;

function PaymentHistoryPage() {
  const { loading, error, data, refetch } = useQuery(GET_PAYMENTS, {
    variables: { userId: USER_ID },
  });

  const [processPayment] = useMutation(PROCESS_PAYMENT, {
    refetchQueries: [{ query: GET_PAYMENTS, variables: { userId: USER_ID } }],
  });

  const [retryPayment] = useMutation(RETRY_PAYMENT, {
    refetchQueries: [{ query: GET_PAYMENTS, variables: { userId: USER_ID } }],
  });

  const [processingPayments, setProcessingPayments] = useState<Set<number>>(
    new Set()
  );

  const handleProcessPayment = async (installmentId: number, amount: number) => {
    const idempotencyKey = `payment-${installmentId}-${Date.now()}`;
    setProcessingPayments((prev) => new Set(prev).add(installmentId));

    try {
      await processPayment({
        variables: {
          input: {
            installmentId,
            amount,
            idempotencyKey,
          },
        },
      });
    } catch (err) {
      console.error('Error processing payment:', err);
    } finally {
      setProcessingPayments((prev) => {
        const next = new Set(prev);
        next.delete(installmentId);
        return next;
      });
    }
  };

  const handleRetryPayment = async (paymentId: number) => {
    const idempotencyKey = `retry-${paymentId}-${Date.now()}`;

    try {
      await retryPayment({
        variables: {
          input: {
            paymentId,
            idempotencyKey,
          },
        },
      });
    } catch (err) {
      console.error('Error retrying payment:', err);
    }
  };

  if (loading) return <LoadingSpinner />;
  if (error)
    return <ErrorMessage error={error} onRetry={() => refetch()} />;

  const payments = data?.payments || [];

  return (
    <div className="px-4 py-6 sm:px-0">
      <div className="mb-8">
        <h2 className="text-3xl font-bold text-gray-900">Payment History</h2>
        <p className="mt-2 text-sm text-gray-600">
          View all payment attempts and their status
        </p>
      </div>

      <div className="bg-white shadow rounded-lg">
        <div className="px-4 py-5 sm:p-6">
          {payments.length > 0 ? (
            <div className="overflow-hidden">
              <table className="min-w-full divide-y divide-gray-200">
                <thead className="bg-gray-50">
                  <tr>
                    <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                      Purchase
                    </th>
                    <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                      Amount
                    </th>
                    <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                      Status
                    </th>
                    <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                      Date
                    </th>
                    <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                      Actions
                    </th>
                  </tr>
                </thead>
                <tbody className="bg-white divide-y divide-gray-200">
                  {payments.map((payment: any) => (
                    <tr key={payment.id}>
                      <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-900">
                        {payment.installment?.purchase?.description || 'N/A'}
                      </td>
                      <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-900">
                        ${parseFloat(payment.amount).toFixed(2)}
                      </td>
                      <td className="px-6 py-4 whitespace-nowrap">
                        <span
                          className={`px-2 inline-flex text-xs leading-5 font-semibold rounded-full ${
                            payment.status === 'PAID'
                              ? 'bg-green-100 text-green-800'
                              : payment.status === 'FAILED'
                              ? 'bg-red-100 text-red-800'
                              : payment.status === 'RETRY_SCHEDULED'
                              ? 'bg-blue-100 text-blue-800'
                              : 'bg-yellow-100 text-yellow-800'
                          }`}
                        >
                          {payment.status}
                        </span>
                      </td>
                      <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-500">
                        {format(new Date(payment.createdAt), 'MMM dd, yyyy HH:mm')}
                      </td>
                      <td className="px-6 py-4 whitespace-nowrap text-sm font-medium">
                        {payment.status === 'FAILED' && (
                          <button
                            onClick={() => handleRetryPayment(payment.id)}
                            className="text-indigo-600 hover:text-indigo-900"
                          >
                            Retry
                          </button>
                        )}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          ) : (
            <p className="text-gray-500">No payment history</p>
          )}
        </div>
      </div>
    </div>
  );
}

export default PaymentHistoryPage;

